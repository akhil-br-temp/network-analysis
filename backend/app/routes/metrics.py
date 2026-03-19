from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from typing import List, Optional
from datetime import datetime, timedelta

from ..models import get_db, NetworkMetric
from ..services import AnomalyDetector

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/")
async def get_metrics(
    device_id: Optional[str] = None,
    interface: Optional[str] = None,
    hours: int = Query(default=24, ge=1, le=168),
    limit: int = Query(default=1000, ge=1, le=10000),
    db: Session = Depends(get_db),
):
    """Get network metrics with optional filters."""
    query = db.query(NetworkMetric)

    cutoff_time = datetime.utcnow() - timedelta(hours=hours)
    query = query.filter(NetworkMetric.timestamp >= cutoff_time)

    if device_id:
        query = query.filter(NetworkMetric.device_id == device_id)
    if interface:
        query = query.filter(NetworkMetric.interface == interface)

    metrics = query.order_by(desc(NetworkMetric.timestamp)).limit(limit).all()

    return {
        "count": len(metrics),
        "metrics": [
            {
                "id": m.id,
                "timestamp": m.timestamp.isoformat(),
                "device_id": m.device_id,
                "interface": m.interface,
                "bandwidth_in": m.bandwidth_in,
                "bandwidth_out": m.bandwidth_out,
                "packet_loss": m.packet_loss,
                "latency": m.latency,
            }
            for m in metrics
        ],
    }


@router.get("/devices")
async def get_devices(db: Session = Depends(get_db)):
    """Get list of all devices."""
    devices = db.query(NetworkMetric.device_id).distinct().all()
    return {"devices": [d[0] for d in devices]}


@router.get("/interfaces/{device_id}")
async def get_interfaces(device_id: str, db: Session = Depends(get_db)):
    """Get interfaces for a specific device."""
    interfaces = db.query(NetworkMetric.interface).filter(
        NetworkMetric.device_id == device_id
    ).distinct().all()
    return {"device_id": device_id, "interfaces": [i[0] for i in interfaces]}


@router.get("/summary")
async def get_metrics_summary(
    device_id: Optional[str] = None,
    hours: int = Query(default=1, ge=1, le=24),
    db: Session = Depends(get_db),
):
    """Get summary statistics for metrics."""
    query = db.query(NetworkMetric)

    cutoff_time = datetime.utcnow() - timedelta(hours=hours)
    query = query.filter(NetworkMetric.timestamp >= cutoff_time)

    if device_id:
        query = query.filter(NetworkMetric.device_id == device_id)

    summary = query.with_entities(
        func.avg(NetworkMetric.bandwidth_in).label("avg_bandwidth_in"),
        func.avg(NetworkMetric.bandwidth_out).label("avg_bandwidth_out"),
        func.avg(NetworkMetric.packet_loss).label("avg_packet_loss"),
        func.avg(NetworkMetric.latency).label("avg_latency"),
        func.max(NetworkMetric.bandwidth_in).label("max_bandwidth_in"),
        func.max(NetworkMetric.bandwidth_out).label("max_bandwidth_out"),
        func.max(NetworkMetric.packet_loss).label("max_packet_loss"),
        func.max(NetworkMetric.latency).label("max_latency"),
        func.count().label("total_records"),
    ).first()

    return {
        "device_id": device_id,
        "time_window_hours": hours,
        "summary": {
            "avg_bandwidth_in": round(summary.avg_bandwidth_in or 0, 2),
            "avg_bandwidth_out": round(summary.avg_bandwidth_out or 0, 2),
            "avg_packet_loss": round(summary.avg_packet_loss or 0, 4),
            "avg_latency": round(summary.avg_latency or 0, 2),
            "max_bandwidth_in": round(summary.max_bandwidth_in or 0, 2),
            "max_bandwidth_out": round(summary.max_bandwidth_out or 0, 2),
            "max_packet_loss": round(summary.max_packet_loss or 0, 4),
            "max_latency": round(summary.max_latency or 0, 2),
            "total_records": summary.total_records,
        },
    }


@router.get("/{device_id}")
async def get_device_metrics(
    device_id: str,
    hours: int = Query(default=24, ge=1, le=168),
    limit: int = Query(default=500, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    """Get metrics for a specific device."""
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)

    metrics = db.query(NetworkMetric).filter(
        NetworkMetric.device_id == device_id,
        NetworkMetric.timestamp >= cutoff_time,
    ).order_by(desc(NetworkMetric.timestamp)).limit(limit).all()

    if not metrics:
        raise HTTPException(status_code=404, detail="Device not found or no metrics available")

    return {
        "device_id": device_id,
        "count": len(metrics),
        "metrics": [
            {
                "id": m.id,
                "timestamp": m.timestamp.isoformat(),
                "interface": m.interface,
                "bandwidth_in": m.bandwidth_in,
                "bandwidth_out": m.bandwidth_out,
                "packet_loss": m.packet_loss,
                "latency": m.latency,
            }
            for m in metrics
        ],
    }