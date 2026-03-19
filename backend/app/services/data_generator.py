import random
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict
import pandas as pd


class NetworkDataGenerator:
    """Generate synthetic network traffic data for testing."""

    DEVICES = [
        {"id": "router-core-01", "interfaces": ["eth0", "eth1", "eth2"]},
        {"id": "router-core-02", "interfaces": ["eth0", "eth1"]},
        {"id": "switch-dist-01", "interfaces": ["port1", "port2", "port3", "port4"]},
        {"id": "switch-dist-02", "interfaces": ["port1", "port2", "port3"]},
        {"id": "server-web-01", "interfaces": ["nic0", "nic1"]},
        {"id": "server-db-01", "interfaces": ["nic0"]},
        {"id": "firewall-01", "interfaces": ["wan", "lan"]},
        {"id": "load-balancer-01", "interfaces": ["frontend", "backend"]},
    ]

    def __init__(self, seed: int = 42):
        random.seed(seed)
        np.random.seed(seed)

    def generate_normal_metrics(
        self,
        start_time: datetime,
        end_time: datetime,
        interval_seconds: int = 60
    ) -> List[Dict]:
        """Generate normal network metrics with realistic patterns."""
        metrics = []
        current_time = start_time

        while current_time <= end_time:
            for device in self.DEVICES:
                for interface in device["interfaces"]:
                    hour = current_time.hour

                    # Simulate daily traffic patterns
                    traffic_multiplier = 1.0
                    if 9 <= hour <= 17:
                        traffic_multiplier = 1.5
                    elif 0 <= hour <= 5:
                        traffic_multiplier = 0.5

                    # Generate metrics with normal distribution
                    bandwidth_in = max(0, np.random.normal(
                        loc=100 * traffic_multiplier,
                        scale=20
                    ))
                    bandwidth_out = max(0, np.random.normal(
                        loc=80 * traffic_multiplier,
                        scale=15
                    ))
                    packet_loss = max(0, min(100, np.random.normal(loc=0.1, scale=0.05)))
                    latency = max(1, np.random.normal(loc=10, scale=2))

                    metrics.append({
                        "timestamp": current_time,
                        "device_id": device["id"],
                        "interface": interface,
                        "bandwidth_in": round(bandwidth_in, 2),
                        "bandwidth_out": round(bandwidth_out, 2),
                        "packet_loss": round(packet_loss, 4),
                        "latency": round(latency, 2),
                    })

            current_time += timedelta(seconds=interval_seconds)

        return metrics

    def inject_anomalies(
        self,
        metrics: List[Dict],
        anomaly_rate: float = 0.02
    ) -> List[Dict]:
        """Inject anomalies into the metrics data."""
        anomaly_indices = random.sample(
            range(len(metrics)),
            int(len(metrics) * anomaly_rate)
        )

        for idx in anomaly_indices:
            metric = metrics[idx]
            anomaly_type = random.choice([
                "bandwidth_spike",
                "bandwidth_drop",
                "packet_loss",
                "latency_spike"
            ])

            if anomaly_type == "bandwidth_spike":
                metric["bandwidth_in"] *= random.uniform(3, 10)
                metric["bandwidth_out"] *= random.uniform(3, 10)
                metric["_anomaly_type"] = "bandwidth_spike"

            elif anomaly_type == "bandwidth_drop":
                metric["bandwidth_in"] *= random.uniform(0.01, 0.1)
                metric["bandwidth_out"] *= random.uniform(0.01, 0.1)
                metric["_anomaly_type"] = "bandwidth_drop"

            elif anomaly_type == "packet_loss":
                metric["packet_loss"] = random.uniform(10, 50)
                metric["_anomaly_type"] = "packet_loss"

            elif anomaly_type == "latency_spike":
                metric["latency"] *= random.uniform(5, 20)
                metric["_anomaly_type"] = "latency_spike"

        return metrics

    def generate_dataset(
        self,
        days: int = 7,
        interval_seconds: int = 60,
        anomaly_rate: float = 0.02
    ) -> pd.DataFrame:
        """Generate a complete dataset with anomalies."""
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)

        metrics = self.generate_normal_metrics(
            start_time,
            end_time,
            interval_seconds
        )

        metrics = self.inject_anomalies(metrics, anomaly_rate)

        df = pd.DataFrame(metrics)
        df = df.sort_values("timestamp").reset_index(drop=True)

        return df

    def generate_realtime_metric(self) -> Dict:
        """Generate a single real-time metric for streaming."""
        device = random.choice(self.DEVICES)
        interface = random.choice(device["interfaces"])

        is_anomaly = random.random() < 0.05

        if is_anomaly:
            anomaly_type = random.choice([
                "bandwidth_spike",
                "packet_loss",
                "latency_spike"
            ])

            if anomaly_type == "bandwidth_spike":
                bandwidth_in = np.random.normal(loc=500, scale=100)
                bandwidth_out = np.random.normal(loc=400, scale=80)
                packet_loss = np.random.normal(loc=0.1, scale=0.05)
                latency = np.random.normal(loc=10, scale=2)
            elif anomaly_type == "packet_loss":
                bandwidth_in = np.random.normal(loc=100, scale=20)
                bandwidth_out = np.random.normal(loc=80, scale=15)
                packet_loss = np.random.uniform(15, 40)
                latency = np.random.normal(loc=10, scale=2)
            else:  # latency_spike
                bandwidth_in = np.random.normal(loc=100, scale=20)
                bandwidth_out = np.random.normal(loc=80, scale=15)
                packet_loss = np.random.normal(loc=0.1, scale=0.05)
                latency = np.random.normal(loc=100, scale=20)
        else:
            bandwidth_in = max(0, np.random.normal(loc=100, scale=20))
            bandwidth_out = max(0, np.random.normal(loc=80, scale=15))
            packet_loss = max(0, min(100, np.random.normal(loc=0.1, scale=0.05)))
            latency = max(1, np.random.normal(loc=10, scale=2))

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "device_id": device["id"],
            "interface": interface,
            "bandwidth_in": round(bandwidth_in, 2),
            "bandwidth_out": round(bandwidth_out, 2),
            "packet_loss": round(packet_loss, 4),
            "latency": round(latency, 2),
        }