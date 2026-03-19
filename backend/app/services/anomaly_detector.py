import numpy as np
import pandas as pd
from typing import List, Dict, Tuple
from datetime import datetime
from sqlalchemy.orm import Session

from ..models import NetworkMetric, Anomaly
from ..config import Z_SCORE_THRESHOLD, WINDOW_SIZE


class AnomalyDetector:
    """Z-score based anomaly detection for network metrics."""

    METRIC_TYPES = ["bandwidth_in", "bandwidth_out", "packet_loss", "latency"]

    def __init__(self, threshold: float = Z_SCORE_THRESHOLD, window_size: int = WINDOW_SIZE):
        self.threshold = threshold
        self.window_size = window_size

    def calculate_z_score(self, value: float, mean: float, std: float) -> float:
        """Calculate Z-score for a value."""
        if std == 0:
            return 0.0
        return (value - mean) / std

    def get_severity(self, z_score: float) -> str:
        """Determine severity based on Z-score."""
        abs_z = abs(z_score)
        if abs_z >= 5:
            return "critical"
        elif abs_z >= 4:
            return "high"
        elif abs_z >= 3.5:
            return "medium"
        else:
            return "low"

    def detect_anomalies_in_window(
        self,
        metrics: List[Dict],
        metric_type: str
    ) -> List[Dict]:
        """Detect anomalies in a window of metrics."""
        if len(metrics) < self.window_size:
            return []

        # Extract values for the metric type
        values = [m[metric_type] for m in metrics]

        # Calculate rolling statistics
        df = pd.DataFrame({metric_type: values})
        df['rolling_mean'] = df[metric_type].rolling(window=self.window_size).mean()
        df['rolling_std'] = df[metric_type].rolling(window=self.window_size).std()

        anomalies = []

        # Check each value after the initial window
        for i in range(self.window_size, len(metrics)):
            value = values[i]
            mean = df['rolling_mean'].iloc[i]
            std = df['rolling_std'].iloc[i]

            if pd.isna(mean) or pd.isna(std) or std == 0:
                continue

            z_score = self.calculate_z_score(value, mean, std)

            if abs(z_score) >= self.threshold:
                anomaly = {
                    "timestamp": metrics[i]["timestamp"],
                    "device_id": metrics[i]["device_id"],
                    "interface": metrics[i]["interface"],
                    "metric_type": metric_type,
                    "value": value,
                    "expected_value": round(mean, 2),
                    "z_score": round(z_score, 2),
                    "severity": self.get_severity(z_score),
                }
                anomalies.append(anomaly)

        return anomalies

    def detect_anomalies(self, metrics: List[Dict]) -> List[Dict]:
        """Detect anomalies across all metric types."""
        if not metrics:
            return []

        all_anomalies = []

        for metric_type in self.METRIC_TYPES:
            anomalies = self.detect_anomalies_in_window(metrics, metric_type)
            all_anomalies.extend(anomalies)

        return all_anomalies

    def detect_realtime(self, metric: Dict, historical_metrics: List[Dict]) -> List[Dict]:
        """Detect anomalies in real-time metric."""
        anomalies = []

        # Combine historical with current metric
        metrics_window = historical_metrics[-self.window_size:] + [metric]

        for metric_type in self.METRIC_TYPES:
            if len(metrics_window) < self.window_size:
                continue

            values = [m[metric_type] for m in metrics_window]
            mean = np.mean(values[:-1])  # Exclude current value
            std = np.std(values[:-1])

            if std == 0:
                continue

            current_value = metric[metric_type]
            z_score = self.calculate_z_score(current_value, mean, std)

            if abs(z_score) >= self.threshold:
                anomaly = {
                    "timestamp": metric["timestamp"],
                    "device_id": metric["device_id"],
                    "interface": metric["interface"],
                    "metric_type": metric_type,
                    "value": current_value,
                    "expected_value": round(mean, 2),
                    "z_score": round(z_score, 2),
                    "severity": self.get_severity(z_score),
                }
                anomalies.append(anomaly)

        return anomalies

    def store_anomalies(self, db: Session, anomalies: List[Dict]) -> List[Anomaly]:
        """Store detected anomalies in database."""
        stored_anomalies = []

        for anomaly_data in anomalies:
            anomaly = Anomaly(
                timestamp=anomaly_data["timestamp"],
                metric_type=anomaly_data["metric_type"],
                severity=anomaly_data["severity"],
                value=anomaly_data["value"],
                expected_value=anomaly_data["expected_value"],
                z_score=anomaly_data["z_score"],
                device_id=anomaly_data["device_id"],
                interface=anomaly_data["interface"],
            )
            db.add(anomaly)
            stored_anomalies.append(anomaly)

        db.commit()
        return stored_anomalies

    def get_anomaly_summary(self, db: Session, hours: int = 24) -> Dict:
        """Get summary of anomalies in the last N hours."""
        from datetime import timedelta

        cutoff_time = datetime.utcnow() - timedelta(hours=hours)

        anomalies = db.query(Anomaly).filter(
            Anomaly.timestamp >= cutoff_time
        ).all()

        summary = {
            "total_anomalies": len(anomalies),
            "by_severity": {
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
            },
            "by_metric_type": {},
            "by_device": {},
        }

        for anomaly in anomalies:
            # Count by severity
            summary["by_severity"][anomaly.severity] += 1

            # Count by metric type
            if anomaly.metric_type not in summary["by_metric_type"]:
                summary["by_metric_type"][anomaly.metric_type] = 0
            summary["by_metric_type"][anomaly.metric_type] += 1

            # Count by device
            if anomaly.device_id not in summary["by_device"]:
                summary["by_device"][anomaly.device_id] = 0
            summary["by_device"][anomaly.device_id] += 1

        return summary