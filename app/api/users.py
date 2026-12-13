"""
api/users.py — /users endpoints.

Currently returns placeholder data.
Step 4 will wire this up to live TrafficLog queries.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database import get_db
from app.models import TrafficLog

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/", summary="List all active users with their bandwidth usage")
def get_users(limit: int = 20, db: Session = Depends(get_db)):
    """
    Returns the most recent bandwidth reading for each IP address.

    Query params:
        limit  – max users to return (default 20)
    """
    rows = (
        db.query(TrafficLog)
        .order_by(desc(TrafficLog.timestamp))
        .limit(limit)
        .all()
    )

    users = []
    seen_ips: set = set()
    for row in rows:
        if row.ip_address not in seen_ips:
            seen_ips.add(row.ip_address)
            users.append({
                "ip_address":    row.ip_address,
                "bytes_sent":    row.bytes_sent,
                "bytes_recv":    row.bytes_recv,
                "packets":       row.packets,
                "bps":           round(row.bps, 2),
                "pps":           round(row.pps, 2),
                "allocated_bps": round(row.allocated_bps, 2) if row.allocated_bps else None,
                "throttled":     row.throttled,
                "rule_action":   row.rule_action,
                "is_anomaly":    row.is_anomaly,
                "timestamp":     str(row.timestamp),
            })

    return {
        "status":      "ok",
        "total_users": len(users),
        "users":       users,
    }


@router.get("/{ip_address}", summary="Get bandwidth history for a specific IP")
def get_user_history(ip_address: str, limit: int = 50, db: Session = Depends(get_db)):
    """
    Returns the last N readings for one specific IP address.

    Path params:
        ip_address – the user's IP (e.g. 192.168.1.5)
    Query params:
        limit      – how many historical records (default 50)
    """
    rows = (
        db.query(TrafficLog)
        .filter(TrafficLog.ip_address == ip_address)
        .order_by(desc(TrafficLog.timestamp))
        .limit(limit)
        .all()
    )

    if not rows:
        return {
            "status":     "not_found",
            "ip_address": ip_address,
            "history":    [],
        }

    history = [
        {
            "bytes_sent": r.bytes_sent,
            "bytes_recv": r.bytes_recv,
            "packets":    r.packets,
            "bps":        round(r.bps, 2),
            "pps":        round(r.pps, 2),
            "timestamp":  str(r.timestamp),
        }
        for r in rows
    ]

    return {
        "status":     "ok",
        "ip_address": ip_address,
        "records":    len(history),
        "history":    history,
    }
