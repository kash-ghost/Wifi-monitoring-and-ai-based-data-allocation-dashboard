"""
monitor/loop.py — Background Monitoring Loop (Part 1, Step 4)

Runs as a daemon thread in the background:
  1. Calls get_traffic_snapshot() every WINDOW_SECONDS
  2. Runs feature engineering
  3. Persists results to the database
  4. Prints a live console summary

Usage (called from main.py startup):
    from app.monitor.loop import start_monitoring_loop
    start_monitoring_loop()
"""

import threading
import time
from datetime import datetime

from app.config import settings
from app.database import SessionLocal
from app.models import TrafficLog, NetworkSnapshot
from app.monitor.traffic import get_traffic_snapshot
from app.features.engineer import compute_user_features, compute_network_features
from app.rules.engine import apply_rules
from app.ai.predictor import predictor
from app.ai.anomaly import anomaly_detector


# ──────────────────────────────────────────────────────────────
# MONITORING LOOP
# ──────────────────────────────────────────────────────────────

def _run_loop():
    """
    Core monitoring loop — runs forever in a background thread.
    Captures one window, engineers features, writes to DB, sleeps.
    """
    print(f"📡  Monitoring loop started (window = {settings.WINDOW_SECONDS}s)")

    while True:
        loop_start = time.time()

        try:
            # ── Step 1: Capture raw traffic ───────────────────
            raw = get_traffic_snapshot()
            if not raw:
                print("⚠️  No traffic data in this window — skipping.")
                time.sleep(settings.WINDOW_SECONDS)
                continue

            # ── Step 2: Feature engineering ───────────────────
            user_features    = compute_user_features(raw, settings.WINDOW_SECONDS)
            network_features = compute_network_features(user_features)

            # ── Step 2.1: AI Congestion Prediction ────────────
            network_features.congestion_level = predictor.predict(network_features)

            # ── Step 2.2: AI Anomaly Detection ────────────────
            anomaly_detector.detect_and_update(user_features)

            # ── Step 2.5: Apply Smart WiFi Control Rules (Part 2) ──
            apply_rules(user_features, network_features, raw)

            # ── Step 3: Persist to database ───────────────────
            db = SessionLocal()
            try:
                # Per-user rows
                for uf in user_features:
                    log = TrafficLog(
                        ip_address = uf.ip_address,
                        bytes_sent = uf.bytes_total // 2,   # split evenly (sim)
                        bytes_recv = uf.bytes_total // 2,
                        packets    = uf.packets,
                        bps        = uf.bps,
                        pps        = uf.pps,
                        allocated_bps = uf.allocated_bps,
                        throttled     = uf.throttled,
                        rule_action   = uf.rule_action,
                        is_anomaly    = uf.is_anomaly,
                    )
                    db.add(log)

                # Network aggregate row
                snap = NetworkSnapshot(
                    active_users  = network_features.active_users,
                    total_bytes   = network_features.total_bytes,
                    total_bps     = network_features.total_bps,
                    total_packets = network_features.total_packets,
                    congestion_level = network_features.congestion_level,
                )
                db.add(snap)
                db.commit()

            except Exception as db_err:
                db.rollback()
                print(f"❌  DB error: {db_err}")
            finally:
                db.close()

            # ── Step 4: Console summary ───────────────────────
            ts = datetime.now().strftime("%H:%M:%S")
            print(
                f"[{ts}] ✅  Users: {network_features.active_users:>3} | "
                f"Total: {network_features.total_mbps:>7.3f} Mbps | "
                f"Heavy: {network_features.heavy_user_count} | "
                f"Idle: {network_features.idle_user_count}"
            )

        except Exception as exc:
            print(f"❌  Monitor loop error: {exc}")

        # ── Sleep for remaining window time (compensate for processing) ──
        elapsed = time.time() - loop_start
        sleep_for = max(0, settings.WINDOW_SECONDS - elapsed)
        time.sleep(sleep_for)


# ──────────────────────────────────────────────────────────────
# PUBLIC STARTER
# ──────────────────────────────────────────────────────────────

def start_monitoring_loop():
    """
    Launches the monitoring loop as a background daemon thread.
    Call this once from main.py's startup event.

    Daemon=True means the thread ends automatically when the
    main process exits — no manual cleanup needed.
    """
    thread = threading.Thread(
        target=_run_loop,
        name="MonitoringLoop",
        daemon=True,
    )
    thread.start()
    print("✅  Monitoring background thread started.")
    return thread
