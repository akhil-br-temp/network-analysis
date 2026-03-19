from sqlalchemy import Column, Integer, String, Float, DateTime, Index
from sqlalchemy.sql import func

from .database import Base


class NetworkMetric(Base):
    """Network traffic metrics model."""
    __tablename__ = "network_metrics"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    device_id = Column(String(100), nullable=False, index=True)
    interface = Column(String(100), nullable=False)
    bandwidth_in = Column(Float, nullable=False)  # Mbps
    bandwidth_out = Column(Float, nullable=False)  # Mbps
    packet_loss = Column(Float, nullable=False)  # Percentage
    latency = Column(Float, nullable=False)  # ms

    # Composite index for efficient queries
    __table_args__ = (
        Index('idx_device_timestamp', 'device_id', 'timestamp'),
    )

    def __repr__(self):
        return f"<NetworkMetric(device_id={self.device_id}, timestamp={self.timestamp})>"