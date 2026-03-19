from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List, Optional
from datetime import datetime, timedelta

from ..models import get_db, Anomaly
from ..services import AnomalyDetector

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


@router.get("/")
async def get_anomalies(
    device_id: Optional[str] = None,
    severity: Optional[str] = None,
    metric_type: Optional[str] = None,
    hours: int = Query(default=24, ge=1, le=168),
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    """Get anomalies with optional filters."""
    query = db.query(Anomaly)

    cutoff_time = datetime.utcnow() - timedelta(hours=hours)
    query = query.filter(Anomaly.timestamp >= cutoff_time)

    if device_id:
        query = query.filter(Anomaly.device_id == device_id)
    if severity:
        query = query.filter(Anomaly.severity == severity)
    if metric_type:
        query = query.filter(Anomaly.metric_type == metric_type)

    anomalies = query.order_by(desc(Anomaly.timestamp)).limit(limit).all()

    return {
        "count": len(anomalies),
        "anomalies": [
            {
                "id": a.id,
                "timestamp": a.timestamp.isoformat(),
                "device_id": a.device_id,
                "interface": a.interface,
                "metric_type": a.metric_type,
                "severity": a.severity,
                "value": a.value,
                "expected_value": a.expected_value,
                "z_score": a.z_score,
            }
            for a in anomalies
        ],
    }


@router.get("/summary")
async def get_anomaly_summary(
    hours: int = Query(default=24, ge=1, le=168),
    db: Session = Depends(get_db),
):
    """Get anomaly summary statistics."""
    detector = AnomalyDetector()
    summary = detector.get_anomaly_summary(db, hours)
    return summary


@router.get("/severities")
async def get_severities(db: Session = Depends(get_db)):
    """Get list of all severity levels."""
    severities = db.query(Anomaly.severity).distinct().all()
    return {"severities": [s[0] for s in severities]}


@router.get("/metric-types")
async def get_metric_types(db: Session = Depends(get_db)):
    """Get list of all metric types with anomalies."""
    types = db.query(Anomaly.metric_type).distinct().all()
    return {"metric_types": [t[0] for t in types]}


@router.get("/top-devices")
async def get_top_devices(
    hours: int = Query(default=24, ge=1, le=168),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Get devices with most anomalies."""
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)

    top_devices = db.query(
        Anomaly.device_id,
        func.count(Anomaly.id).label("anomaly_count"),
    ).filter(
        Anomaly.timestamp >= cutoff_time,
    ).group_by(
        Anomaly.device_id
    ).order_by(
        desc("anomaly_count")
    ).limit(limit).all()

    return {
        "time_window_hours": hours,
        "top_devices": [
            {"device_id": d.device_id, "anomaly_count": d.anomaly_count}
            for d in top_devices
        ],
    }


@router.get("/{anomaly_id}")
async def get_anomaly(anomaly_id: int, db: Session = Depends(get_db)):
    """Get a specific anomaly by ID."""
    anomaly = db.query(Anomaly).filter(Anomaly.id == anomaly_id).first()

    if not anomaly:
        raise HTTPException(status_code=404, detail="Anomaly not found")

    return {
        "id": anomaly.id,
        "timestamp": anomaly.timestamp.isoformat(),
        "device_id": anomaly.device_id,
        "interface": anomaly.interface,
        "metric_type": anomaly.metric_type,
        "severity": anomaly.severity,
        "value": anomaly.value,
        "expected_value": anomaly.expected_value,
        "z_score": anomaly.z_score,
    }


@router.get("/device/{device_id}")
async def get_device_anomalies(
    device_id: str,
    hours: int = Query(default=24, ge=1, le=168),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Get anomalies for a specific device."""
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)

    anomalies = db.query(Anomaly).filter(
        Anomaly.device_id == device_id,
        Anomaly.timestamp >= cutoff_time,
    ).order_by(desc(Anomaly.timestamp)).limit(limit).all()

    return {
        "device_id": device_id,
        "count": len(anomalies),
        "anomalies": [
            {
                "id": a.id,
                "timestamp": a.timestamp.isoformat(),
                "interface": a.interface,
                "metric_type": a.metric_type,
                "severity": a.severity,
                "value": a.value,
                "expected_value": a.expected_value,
                "z_score": a.z_score,
            }
            for a in anomalies
        ],
    }