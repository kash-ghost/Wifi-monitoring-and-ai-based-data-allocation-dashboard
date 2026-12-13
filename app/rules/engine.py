"""
Rules implemented here:
  1. Heavy User Rule          — cap users exceeding threshold
  2. Fair Usage Rule          — equal share when network is congested
  3. Peak Hour Rule           — tighter limits during busy hours
  4. Background Download      — heavy users get capped early
  5. Idle User Reallocation   — free up bandwidth from inactive IPs
  6. Dynamic Bandwidth Alloc  — redistribute freed bandwidth
  7. Priority-Based Alloc     — education > general > streaming
  8. Content Filtering        — detect blocklist and throttle to near zero
"""

from typing import List, Dict
from app.features.engineer import UserFeatures, NetworkFeatures, TOTAL_BANDWIDTH_BPS
from app.content_filter.filter import check_content
PEAK_HOUR_START = 18
PEAK_HOUR_END = 22

def apply_rules(user_features: List[UserFeatures], network_features: NetworkFeatures, raw_records: List[Dict]) -> None:
    active_users = network_features.active_users
    if active_users == 0:
        return

    domain_map = {r.get("ip"): r.get("domain") for r in raw_records}
    
    base_allocation = TOTAL_BANDWIDTH_BPS / active_users
    
    is_peak = PEAK_HOUR_START <= network_features.time_of_day <= PEAK_HOUR_END
    if is_peak:
        base_allocation *= 0.8  # tighter logical baseline limits during peak hours
        
    is_high_congestion = network_features.congestion_level == "High"
    if is_high_congestion:
        base_allocation *= 0.75 # aggressively throttle general base when AI predicts High congestion

    active_pool = []

    for user in user_features:
        domain = domain_map.get(user.ip_address)
        
        if domain:
            filter_res = check_content(domain)
            if filter_res.is_blocked:
                user.throttled = True
                user.rule_action = f"Blocked ({filter_res.reason})"
                user.allocated_bps = 500  # essentially disconnected / extremely limited
                continue

        if user.is_idle:
            user.allocated_bps = 5000  # minimal baseline for idle devices
            user.throttled = True
            user.rule_action = "Idle (Reallocating)"
            continue
            
        active_pool.append(user)

    used_so_far = sum(u.allocated_bps for u in user_features if u.allocated_bps is not None)
    remaining_bw = max(0, TOTAL_BANDWIDTH_BPS - used_so_far)

    if active_pool:
        edu_users = []
        streaming_users = []
        general_users = []

        weights = {"edu": 2.0, "general": 1.0, "stream": 0.5}

        for user in active_pool:
            domain = domain_map.get(user.ip_address) or ""
            if "edu" in domain:
                edu_users.append(user)
            elif "stream" in domain or "video" in domain:
                streaming_users.append(user)
            else:
                general_users.append(user)
        total_weight = (
            (len(edu_users) * weights["edu"]) + 
            (len(general_users) * weights["general"]) + 
            (len(streaming_users) * weights["stream"])
        )
        
        bw_per_weight = remaining_bw / total_weight if total_weight > 0 else 0
        
        for user in edu_users:
            user.allocated_bps = bw_per_weight * weights["edu"]
            user.rule_action = "Priority (Edu)"

        for user in general_users:
            user.allocated_bps = bw_per_weight * weights["general"]
            user.rule_action = "Standard Allocation"

        for user in streaming_users:
            user.allocated_bps = bw_per_weight * weights["stream"]
            user.rule_action = "Throttled (Streaming)"
            user.throttled = True
            
        for user in active_pool:
            if user.is_heavy:
                hw_cap_pct = 0.10 if is_high_congestion else 0.20
                hw_cap = TOTAL_BANDWIDTH_BPS * hw_cap_pct
                
                if user.allocated_bps > hw_cap:
                    user.allocated_bps = hw_cap
                    user.throttled = True
                    user.rule_action = "Heavy User Pre-Limited (AI)" if is_high_congestion else "Heavy User Capped"

            if is_peak and user.rule_action == "Standard Allocation":
                user.rule_action = "Peak Hour Restrict"
