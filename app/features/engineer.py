"""
features/engineer.py — Feature Engineering Module (Part 1, Step 3)

Takes raw per-IP traffic records (from monitor/traffic.py) and
computes the features needed by:
  - the API endpoints (Part 1)
  - the Rule Engine (Part 2)
  - the AI models (Part 3)

Public interface:
    compute_user_features(raw_records, window_seconds) -> list[UserFeatures]
    compute_network_features(user_features)            -> NetworkFeatures
"""

from dataclasses import dataclass, field, asdict
from typing import Optional
from datetime import datetime

from app.config import settings
@dataclass
class UserFeatures:
    """
    Computed per-user features for one monitoring window.

    All "bps" values are bytes per second (not bits).
    Multiply by 8 to convert to bps for display purposes.
    """
    ip_address:     str
    bytes_total:    int   = 0     # total bytes in the window
    packets:        int   = 0     # total packets in the window
    bps:            float = 0.0   # bytes per second
    pps:            float = 0.0   # packets per second
    mbps:           float = 0.0   # megabits per second (for display)
    is_heavy:       bool  = False  # flagged as heavy user
    is_idle:        bool  = False  # flagged as idle (near-zero traffic)
    is_anomaly:     bool  = False  # flagged by Part 3 AI Anomaly detector
    # Filled by Part 2 rule engine:
    allocated_bps:  Optional[float] = None   # assigned bandwidth cap
    throttled:      bool = False             # is this user throttled?
    rule_action:    Optional[str]  = None    # which rule triggered

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class NetworkFeatures:
    """
    Aggregate features for the whole network in one window.
    These feed directly into the Part 3 AI congestion predictor.
    """
    active_users:        int   = 0
    total_bytes:         int   = 0
    total_bps:           float = 0.0
    total_mbps:          float = 0.0   # megabits per second
    avg_bps_per_user:    float = 0.0
    peak_bps:            float = 0.0   # heaviest single user
    total_packets:       int   = 0
    heavy_user_count:    int   = 0
    idle_user_count:     int   = 0
    # Computed for Part 3 AI input feature: time_of_day (0-23)
    time_of_day:         int   = field(default_factory=lambda: datetime.now().hour)
    # Filled by Part 3:
    congestion_level:    Optional[str] = None  # "Low" | "Medium" | "High"

    def to_dict(self) -> dict:
        return asdict(self)


# ──────────────────────────────────────────────────────────────
# THRESHOLDS  (tune these to adjust sensitivity)
# ──────────────────────────────────────────────────────────────

# A user is "heavy" if their bandwidth exceeds this fraction
# of the theoretical max (e.g. if limit=50 Mbps, >35% = heavy)
HEAVY_USER_THRESHOLD_FRACTION = 0.35

# A user is "idle" if their usage is below this many bytes/sec
IDLE_USER_BPS_THRESHOLD = 500   # 500 B/s ≈ just keepalive pings

# Assumed total available bandwidth to distribute (bytes/sec)
# 50 Mbps = 6,250,000 B/s  — change per your router's uplink
TOTAL_BANDWIDTH_BPS = 6_250_000


# ──────────────────────────────────────────────────────────────
# CORE FUNCTIONS
# ──────────────────────────────────────────────────────────────

def compute_user_features(
    raw_records: list[dict],
    window_seconds: int = None,
) -> list[UserFeatures]:
    """
    Convert raw traffic records into per-user feature objects.

    Args:
        raw_records:     output of get_traffic_snapshot()
                         [{"ip": str, "bytes": int, "packets": int}, ...]
        window_seconds:  duration of the monitoring window

    Returns:
        list of UserFeatures, one per active IP
    """
    window = window_seconds or settings.WINDOW_SECONDS

    user_features: list[UserFeatures] = []
    for record in raw_records:
        ip      = record.get("ip", "0.0.0.0")
        total_b = record.get("bytes", 0)
        pkts    = record.get("packets", 0)

        bps  = total_b / window if window > 0 else 0.0
        pps  = pkts    / window if window > 0 else 0.0
        mbps = (bps * 8) / 1_000_000   # convert B/s → Mbps

        is_heavy = bps > (TOTAL_BANDWIDTH_BPS * HEAVY_USER_THRESHOLD_FRACTION)
        is_idle  = bps < IDLE_USER_BPS_THRESHOLD

        user_features.append(UserFeatures(
            ip_address  = ip,
            bytes_total = total_b,
            packets     = pkts,
            bps         = round(bps,  2),
            pps         = round(pps,  2),
            mbps        = round(mbps, 4),
            is_heavy    = is_heavy,
            is_idle     = is_idle,
        ))

    # Sort: heaviest user first (useful for dashboard top-N list)
    user_features.sort(key=lambda u: u.bps, reverse=True)
    return user_features


def compute_network_features(
    user_features: list[UserFeatures],
) -> NetworkFeatures:
    """
    Roll up per-user features into a single network-wide snapshot.

    Args:
        user_features: output of compute_user_features()

    Returns:
        NetworkFeatures with aggregate stats + AI input fields
    """
    if not user_features:
        return NetworkFeatures()

    total_bytes   = sum(u.bytes_total for u in user_features)
    total_packets = sum(u.packets     for u in user_features)
    total_bps     = sum(u.bps         for u in user_features)
    total_mbps    = (total_bps * 8) / 1_000_000
    active_users  = len(user_features)
    peak_bps      = max(u.bps for u in user_features)
    avg_bps       = total_bps / active_users if active_users else 0.0
    heavy_count   = sum(1 for u in user_features if u.is_heavy)
    idle_count    = sum(1 for u in user_features if u.is_idle)

    return NetworkFeatures(
        active_users     = active_users,
        total_bytes      = total_bytes,
        total_bps        = round(total_bps,   2),
        total_mbps       = round(total_mbps,  4),
        avg_bps_per_user = round(avg_bps,     2),
        peak_bps         = round(peak_bps,    2),
        total_packets    = total_packets,
        heavy_user_count = heavy_count,
        idle_user_count  = idle_count,
        time_of_day      = datetime.now().hour,
    )
