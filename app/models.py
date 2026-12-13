from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean
from sqlalchemy.sql import func
from app.database import Base


class TrafficLog(Base):
    """
    One row = one user's bandwidth snapshot in a given window.

    Columns:
        id           – auto PK
        ip_address   – user's IP (e.g. "192.168.1.5")
        bytes_sent   – total bytes from this IP in the window
        bytes_recv   – total bytes to this IP in the window
        packets      – total packets involving this IP
        bps          – bytes per second (computed)
        pps          – packets per second (computed)
        timestamp    – when this row was inserted (auto)
    """
    __tablename__ = "traffic_log"

    id          = Column(Integer, primary_key=True, index=True)
    ip_address  = Column(String(45), nullable=False, index=True)
    bytes_sent  = Column(Integer, default=0)
    bytes_recv  = Column(Integer, default=0)
    packets     = Column(Integer, default=0)
    bps         = Column(Float,   default=0.0)   # bytes per second
    pps         = Column(Float,   default=0.0)   # packets per second
    allocated_bps = Column(Float, nullable=True)
    throttled   = Column(Boolean, default=False)
    rule_action = Column(String(100), nullable=True)    
    is_anomaly  = Column(Boolean, default=False)
    timestamp   = Column(DateTime, server_default=func.now())

    def __repr__(self):
        return f"<TrafficLog ip={self.ip_address} bps={self.bps:.1f}>"


class NetworkSnapshot(Base):
    """
    One row = aggregate stats for the entire network in one window.

    Columns:
        id              – auto PK
        active_users    – count of distinct IPs seen
        total_bytes     – sum of all bytes in the window
        total_bps       – total bandwidth in bytes/second
        total_packets   – total packets in the window
        timestamp       – when this snapshot was recorded (auto)
    """
    __tablename__ = "network_snapshot"

    id            = Column(Integer, primary_key=True, index=True)
    active_users  = Column(Integer, default=0)
    total_bytes   = Column(Integer, default=0)
    total_bps     = Column(Float,   default=0.0)
    total_packets = Column(Integer, default=0)
    congestion_level = Column(String(50), nullable=True)
    timestamp     = Column(DateTime, server_default=func.now())

    def __repr__(self):
        return (
            f"<NetworkSnapshot users={self.active_users} "
            f"total_bps={self.total_bps:.1f}>"
        )
