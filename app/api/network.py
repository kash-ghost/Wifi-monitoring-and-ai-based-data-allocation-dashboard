"""
api/network.py — /network endpoints.

Returns aggregate network statistics from NetworkSnapshot table.
Step 4 will wire this up to live data from the monitoring loop.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from app.database import get_db
from app.models import NetworkSnapshot

router = APIRouter(prefix="/network", tags=["Network"])


@router.get("/", summary="Get the latest network-wide statistics")
def get_network_status(db: Session = Depends(get_db)):
    """
    Returns the most recent NetworkSnapshot — the current state
    of the whole WiFi network in one call.
    """
    latest = (
        db.query(NetworkSnapshot)
        .order_by(desc(NetworkSnapshot.timestamp))
        .first()
    )

    if not latest:
        return {
            "status":        "no_data",
            "message":       "No network snapshots yet. Start the monitor.",
            "active_users":  0,
            "total_bytes":   0,
            "total_bps":     0.0,
            "total_packets": 0,
            "congestion_level": "Unknown",
            "timestamp":     None,
        }

    return {
        "status":        "ok",
        "active_users":  latest.active_users,
        "total_bytes":   latest.total_bytes,
        "total_bps":     round(latest.total_bps, 2),
        "total_bps_mbps": round(latest.total_bps / 1_000_000, 4),   # human-friendly
        "total_packets": latest.total_packets,
        "congestion_level": latest.congestion_level,
        "timestamp":     str(latest.timestamp),
    }


@router.get("/history", summary="Get network usage history (last N snapshots)")
def get_network_history(limit: int = 100, db: Session = Depends(get_db)):
    """
    Returns the last N network snapshots for charting / trend analysis.

    Query params:
        limit – number of records (default 100)
    """
    rows = (
        db.query(NetworkSnapshot)
        .order_by(desc(NetworkSnapshot.timestamp))
        .limit(limit)
        .all()
    )

    history = [
        {
            "active_users":  r.active_users,
            "total_bytes":   r.total_bytes,
            "total_bps":     round(r.total_bps, 2),
            "total_bps_mbps": round(r.total_bps / 1_000_000, 4),
            "total_packets": r.total_packets,
            "congestion_level": r.congestion_level,
            "timestamp":     str(r.timestamp),
        }
        for r in rows
    ]

    if history:
        avg_bps = sum(h["total_bps"] for h in history) / len(history)
        peak_bps = max(h["total_bps"] for h in history)
    else:
        avg_bps = peak_bps = 0.0

    return {
        "status":        "ok",
        "records":       len(history),
        "avg_bps":       round(avg_bps, 2),
        "peak_bps":      round(peak_bps, 2),
        "avg_bps_mbps":  round(avg_bps / 1_000_000, 4),
        "peak_bps_mbps": round(peak_bps / 1_000_000, 4),
        "history":       history,
    }


@router.get("/summary", summary="Quick stats summary for the dashboard")
def get_summary(db: Session = Depends(get_db)):
    """
    Lightweight endpoint for the dashboard header cards.
    Returns single-value KPIs.
    """
    total_snapshots = db.query(func.count(NetworkSnapshot.id)).scalar()
    latest = (
        db.query(NetworkSnapshot)
        .order_by(desc(NetworkSnapshot.timestamp))
        .first()
    )

    return {
        "status":           "ok",
        "total_snapshots":  total_snapshots,
        "current_users":    latest.active_users  if latest else 0,
        "current_bps":      round(latest.total_bps, 2) if latest else 0.0,
        "current_bps_mbps": round(latest.total_bps / 1_000_000, 4) if latest else 0.0,
        "congestion_level": latest.congestion_level if latest else "Unknown",
        "last_updated":     str(latest.timestamp) if latest else None,
    }
