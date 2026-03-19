from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Index
from sqlalchemy.sql import func

from .database import Base


class Anomaly(Base):
    """Detected anomalies model."""
    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    metric_type = Column(String(50), nullable=False, index=True)  # bandwidth_in, bandwidth_out, packet_loss, latency
    severity = Column(String(20), nullable=False, index=True)  # low, medium, high, critical
    value = Column(Float, nullable=False)
    expected_value = Column(Float, nullable=False)
    z_score = Column(Float, nullable=False)
    device_id = Column(String(100), nullable=False, index=True)
    interface = Column(String(100), nullable=False)

    # Composite index for efficient queries
    __table_args__ = (
        Index('idx_severity_timestamp', 'severity', 'timestamp'),
        Index('idx_device_metric', 'device_id', 'metric_type'),
    )

    def __repr__(self):
        return f"<Anomaly(device_id={self.device_id}, metric_type={self.metric_type}, severity={self.severity})>"