from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from ..models import get_db, Anomaly, RCAResult
from ..services import RCAEngine

router = APIRouter(prefix="/rca", tags=["rca"])


@router.get("/{anomaly_id}")
async def get_rca_for_anomaly(
    anomaly_id: int,
    db: Session = Depends(get_db),
):
    """Get RCA result for a specific anomaly."""
    # Check if anomaly exists
    anomaly = db.query(Anomaly).filter(Anomaly.id == anomaly_id).first()
    if not anomaly:
        raise HTTPException(status_code=404, detail="Anomaly not found")

    rca_engine = RCAEngine()
    rca_result = rca_engine.get_rca_for_anomaly(db, anomaly_id)

    if not rca_result:
        # Perform RCA if not already done
        rca_result = rca_engine.perform_rca(db, anomaly)

    return {
        "id": rca_result.id,
        "anomaly_id": rca_result.anomaly_id,
        "root_cause": rca_result.root_cause,
        "confidence_score": rca_result.confidence_score,
        "related_devices": rca_result.related_devices,
        "analysis_method": rca_result.analysis_method,
        "created_at": rca_result.created_at.isoformat(),
        "anomaly": {
            "device_id": anomaly.device_id,
            "interface": anomaly.interface,
            "metric_type": anomaly.metric_type,
            "severity": anomaly.severity,
            "timestamp": anomaly.timestamp.isoformat(),
        },
    }


@router.post("/{anomaly_id}/analyze")
async def analyze_anomaly(
    anomaly_id: int,
    db: Session = Depends(get_db),
):
    """Trigger RCA analysis for an anomaly."""
    anomaly = db.query(Anomaly).filter(Anomaly.id == anomaly_id).first()
    if not anomaly:
        raise HTTPException(status_code=404, detail="Anomaly not found")

    rca_engine = RCAEngine()

    # Delete existing RCA if any
    existing_rca = rca_engine.get_rca_for_anomaly(db, anomaly_id)
    if existing_rca:
        db.delete(existing_rca)
        db.commit()

    # Perform new RCA
    rca_result = rca_engine.perform_rca(db, anomaly)

    return {
        "id": rca_result.id,
        "anomaly_id": rca_result.anomaly_id,
        "root_cause": rca_result.root_cause,
        "confidence_score": rca_result.confidence_score,
        "related_devices": rca_result.related_devices,
        "analysis_method": rca_result.analysis_method,
        "created_at": rca_result.created_at.isoformat(),
    }


@router.get("/")
async def get_rca_results(
    hours: int = Query(default=24, ge=1, le=168),
    min_confidence: float = Query(default=0.0, ge=0.0, le=1.0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Get RCA results with optional filters."""
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)

    query = db.query(RCAResult).filter(
        RCAResult.created_at >= cutoff_time,
        RCAResult.confidence_score >= min_confidence,
    )

    rca_results = query.order_by(RCAResult.created_at.desc()).limit(limit).all()

    results = []
    for rca in rca_results:
        anomaly = db.query(Anomaly).filter(Anomaly.id == rca.anomaly_id).first()
        results.append({
            "id": rca.id,
            "anomaly_id": rca.anomaly_id,
            "root_cause": rca.root_cause,
            "confidence_score": rca.confidence_score,
            "related_devices": rca.related_devices,
            "analysis_method": rca.analysis_method,
            "created_at": rca.created_at.isoformat(),
            "anomaly": {
                "device_id": anomaly.device_id,
                "severity": anomaly.severity,
                "metric_type": anomaly.metric_type,
            } if anomaly else None,
        })

    return {
        "count": len(results),
        "rca_results": results,
    }


@router.get("/health")
async def get_network_health(
    hours: int = Query(default=1, ge=1, le=24),
    db: Session = Depends(get_db),
):
    """Get network health score based on anomalies."""
    rca_engine = RCAEngine()
    health = rca_engine.get_network_health_score(db, hours)
    return health


@router.get("/top-causes")
async def get_top_root_causes(
    hours: int = Query(default=24, ge=1, le=168),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    """Get most common root causes."""
    from sqlalchemy import func

    cutoff_time = datetime.utcnow() - timedelta(hours=hours)

    top_causes = db.query(
        RCAResult.root_cause,
        RCAResult.analysis_method,
        func.count(RCAResult.id).label("count"),
        func.avg(RCAResult.confidence_score).label("avg_confidence"),
    ).filter(
        RCAResult.created_at >= cutoff_time,
    ).group_by(
        RCAResult.root_cause,
        RCAResult.analysis_method,
    ).order_by(
        func.count(RCAResult.id).desc()
    ).limit(limit).all()

    return {
        "time_window_hours": hours,
        "top_root_causes": [
            {
                "root_cause": cause.root_cause,
                "analysis_method": cause.analysis_method,
                "count": cause.count,
                "avg_confidence": round(cause.avg_confidence, 2),
            }
            for cause in top_causes
        ],
    }