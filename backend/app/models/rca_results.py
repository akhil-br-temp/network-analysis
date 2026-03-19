from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey, Index
from sqlalchemy.sql import func

from .database import Base


class RCAResult(Base):
    """Root Cause Analysis results model."""
    __tablename__ = "rca_results"

    id = Column(Integer, primary_key=True, index=True)
    anomaly_id = Column(Integer, ForeignKey("anomalies.id"), nullable=False, index=True)
    root_cause = Column(String(500), nullable=False)
    confidence_score = Column(Float, nullable=False)  # 0.0 to 1.0
    related_devices = Column(JSON, nullable=False)  # List of affected device IDs
    analysis_method = Column(String(100), nullable=False)  # correlation, topology, rule_based
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Composite index for efficient queries
    __table_args__ = (
        Index('idx_anomaly_confidence', 'anomaly_id', 'confidence_score'),
    )

    def __repr__(self):
        return f"<RCAResult(anomaly_id={self.anomaly_id}, root_cause={self.root_cause[:50]})>"