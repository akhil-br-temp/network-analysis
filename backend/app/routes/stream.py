from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
from typing import List
import asyncio
import json
from datetime import datetime

from ..models import get_db, NetworkMetric, Anomaly
from ..services import NetworkDataGenerator, AnomalyDetector

router = APIRouter(tags=["stream"])


class ConnectionManager:
    """Manage WebSocket connections."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


@router.websocket("/ws/stream")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time network metrics streaming."""
    await manager.connect(websocket)

    data_generator = NetworkDataGenerator()
    detector = AnomalyDetector()
    historical_metrics = []

    try:
        while True:
            # Generate real-time metric
            metric = data_generator.generate_realtime_metric()

            # Store in historical for anomaly detection
            historical_metrics.append(metric)
            if len(historical_metrics) > 1000:
                historical_metrics = historical_metrics[-500:]

            # Detect anomalies
            anomalies = detector.detect_realtime(metric, historical_metrics)

            # Prepare message
            message = {
                "type": "metric",
                "data": metric,
                "anomalies": anomalies,
                "timestamp": datetime.utcnow().isoformat(),
            }

            # Send to client
            await websocket.send_json(message)

            # Wait before next update
            await asyncio.sleep(1)

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        manager.disconnect(websocket)


@router.websocket("/ws/anomalies")
async def anomaly_websocket(websocket: WebSocket):
    """WebSocket endpoint for real-time anomaly alerts."""
    await manager.connect(websocket)

    data_generator = NetworkDataGenerator()
    detector = AnomalyDetector()
    historical_metrics = []

    try:
        while True:
            # Generate real-time metric
            metric = data_generator.generate_realtime_metric()

            # Store in historical for anomaly detection
            historical_metrics.append(metric)
            if len(historical_metrics) > 1000:
                historical_metrics = historical_metrics[-500:]

            # Detect anomalies
            anomalies = detector.detect_realtime(metric, historical_metrics)

            # Only send if there are anomalies
            if anomalies:
                message = {
                    "type": "anomaly_alert",
                    "anomalies": anomalies,
                    "source_metric": metric,
                    "timestamp": datetime.utcnow().isoformat(),
                }
                await websocket.send_json(message)

            # Wait before next check
            await asyncio.sleep(1)

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        manager.disconnect(websocket)


@router.get("/stream/status")
async def get_stream_status():
    """Get current streaming status."""
    return {
        "active_connections": len(manager.active_connections),
        "status": "running",
    }