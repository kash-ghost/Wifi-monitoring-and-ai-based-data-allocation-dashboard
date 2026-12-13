"""
monitor/traffic.py — Network Monitoring Module (Part 1, Step 2)

Two modes controlled by config.USE_SIMULATOR:
  - SIMULATOR (default, no admin needed): generates realistic fake traffic
  - LIVE CAPTURE (requires admin/root + Scapy + Npcap on Windows):
    sniffs real packets from the network interface

Public interface:
    get_traffic_snapshot() -> list[dict]

Each dict in the list:
    {
        "ip":      str,    # source IP
        "bytes":   int,    # bytes transferred
        "packets": int,    # packet count
    }
"""

import random
import time
from datetime import datetime
from typing import Optional

from app.config import settings
from app.content_filter.filter import simulate_user_traffic_content


# ──────────────────────────────────────────────────────────────
# SIMULATOR MODE
# Generates synthetic but realistic-looking WiFi traffic data.
# Useful for development, demos, and Windows without Npcap.
# ──────────────────────────────────────────────────────────────

# Subnet we simulate (typical home/office router range)
_SUBNET = "192.168.1."

# Stable pool of "user" IPs — persists across snapshots
_USER_POOL: list[str] = [f"{_SUBNET}{i}" for i in range(2, 51)]

# Simulate some persistent heavy users
_HEAVY_USERS: set[str] = set(random.sample(_USER_POOL, 3))


def _simulate_snapshot() -> list[dict]:
    """
    Generate one window of fake traffic data.

    Returns a list of per-IP usage dicts for the current window.
    Heavy users consume 5–20x more than normal users.
    Some users are idle (very low traffic) to test idle-reallocation.
    """
    # Pick a random number of active users for this window
    n_users = random.randint(settings.SIM_MIN_USERS, settings.SIM_MAX_USERS)
    active_ips = random.sample(_USER_POOL, n_users)

    result = []
    for ip in active_ips:
        if ip in _HEAVY_USERS:
            # Heavy user: large sustained download/upload
            bytes_used = random.randint(200_000, settings.SIM_MAX_BYTES)
            packets    = random.randint(200, 600)
        elif random.random() < 0.15:
            # Idle user: almost no traffic (background pings)
            bytes_used = random.randint(100, 2_000)
            packets    = random.randint(1, 5)
        else:
            # Normal user
            bytes_used = random.randint(settings.SIM_MIN_BYTES, 100_000)
            packets    = random.randint(10, 200)

        result.append({
            "ip":      ip,
            "bytes":   bytes_used,
            "packets": packets,
            "domain":  simulate_user_traffic_content(),
        })

    return result


# ──────────────────────────────────────────────────────────────
# LIVE CAPTURE MODE (requires Npcap + admin on Windows)
# ──────────────────────────────────────────────────────────────

def _live_snapshot(duration: int = None) -> list[dict]:
    """
    Capture real packets for `duration` seconds using Scapy.
    Aggregates by source IP.

    Requires:
      - Npcap installed (https://npcap.com)
      - Python running as Administrator
      - CAPTURE_INTERFACE set correctly in config

    Falls back to simulator if Scapy is unavailable.
    """
    window = duration or settings.WINDOW_SECONDS

    try:
        from scapy.all import sniff, IP  # type: ignore
    except ImportError:
        print("⚠️  Scapy not available — falling back to simulator.")
        return _simulate_snapshot()

    traffic: dict[str, dict] = {}

    def _process_packet(pkt):
        if IP in pkt:
            src = pkt[IP].src
            size = len(pkt)
            if src not in traffic:
                traffic[src] = {"ip": src, "bytes": 0, "packets": 0}
            traffic[src]["bytes"]   += size
            traffic[src]["packets"] += 1

    try:
        sniff(
            iface=settings.CAPTURE_INTERFACE,
            prn=_process_packet,
            timeout=window,
            store=False,
        )
    except Exception as exc:
        print(f"⚠️  Live capture failed ({exc}) — using simulator.")
        return _simulate_snapshot()

    return list(traffic.values())


# ──────────────────────────────────────────────────────────────
# PUBLIC API
# ──────────────────────────────────────────────────────────────

def get_traffic_snapshot(duration: Optional[int] = None) -> list[dict]:
    """
    Main entry point for the monitoring module.

    Returns a list of per-IP usage records for one time window.
    Automatically chooses simulator vs live capture based on config.

    Args:
        duration: override window length in seconds (optional)

    Returns:
        [{"ip": "192.168.1.x", "bytes": int, "packets": int}, ...]
    """
    if settings.USE_SIMULATOR:
        return _simulate_snapshot()
    else:
        return _live_snapshot(duration)
