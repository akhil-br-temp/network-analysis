from typing import List, Dict, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import json

from ..models import Anomaly, RCAResult, NetworkMetric


class RCAEngine:
    """Root Cause Analysis engine for network anomalies."""

    # Network topology (simplified)
    TOPOLOGY = {
        "router-core-01": ["router-core-02", "switch-dist-01", "switch-dist-02"],
        "router-core-02": ["router-core-01", "switch-dist-01"],
        "switch-dist-01": ["router-core-01", "router-core-02", "server-web-01", "server-db-01"],
        "switch-dist-02": ["router-core-01", "firewall-01", "load-balancer-01"],
        "server-web-01": ["switch-dist-01", "load-balancer-01"],
        "server-db-01": ["switch-dist-01"],
        "firewall-01": ["switch-dist-02", "load-balancer-01"],
        "load-balancer-01": ["switch-dist-02", "server-web-01", "firewall-01"],
    }

    # Rule-based RCA patterns
    RCA_RULES = [
        {
            "name": "link_congestion",
            "conditions": {
                "metric_types": ["bandwidth_in", "bandwidth_out"],
                "pattern": "high",
            },
            "root_cause": "Link congestion detected - high bandwidth utilization",
            "confidence": 0.85,
        },
        {
            "name": "packet_loss_link",
            "conditions": {
                "metric_types": ["packet_loss", "latency"],
                "pattern": "correlated",
            },
            "root_cause": "Packet loss with high latency indicates link quality issues",
            "confidence": 0.80,
        },
        {
            "name": "device_overload",
            "conditions": {
                "metric_types": ["bandwidth_in", "bandwidth_out", "latency"],
                "pattern": "all_high",
            },
            "root_cause": "Device overload - multiple metrics elevated simultaneously",
            "confidence": 0.75,
        },
        {
            "name": "upstream_issue",
            "conditions": {
                "metric_types": ["bandwidth_in"],
                "pattern": "low",
            },
            "root_cause": "Upstream connectivity issue - reduced incoming traffic",
            "confidence": 0.70,
        },
    ]

    def __init__(self):
        pass

    def get_related_devices(self, device_id: str) -> List[str]:
        """Get devices connected to the given device."""
        return self.TOPOLOGY.get(device_id, [])

    def get_upstream_devices(self, device_id: str) -> List[str]:
        """Get upstream devices (devices that connect to this device)."""
        upstream = []
        for device, connections in self.TOPOLOGY.items():
            if device_id in connections:
                upstream.append(device)
        return upstream

    def analyze_correlation(
        self,
        db: Session,
        anomaly: Anomaly,
        time_window_minutes: int = 10
    ) -> List[Dict]:
        """Find correlated anomalies in the network."""
        start_time = anomaly.timestamp - timedelta(minutes=time_window_minutes)
        end_time = anomaly.timestamp + timedelta(minutes=time_window_minutes)

        # Get related devices
        related_devices = self.get_related_devices(anomaly.device_id)
        all_devices = [anomaly.device_id] + related_devices

        # Find anomalies in related devices within time window
        correlated_anomalies = db.query(Anomaly).filter(
            Anomaly.timestamp >= start_time,
            Anomaly.timestamp <= end_time,
            Anomaly.device_id.in_(all_devices),
            Anomaly.id != anomaly.id,
        ).all()

        correlations = []
        for corr_anomaly in correlated_anomalies:
            correlation = {
                "device_id": corr_anomaly.device_id,
                "metric_type": corr_anomaly.metric_type,
                "severity": corr_anomaly.severity,
                "time_diff_seconds": abs(
                    (corr_anomaly.timestamp - anomaly.timestamp).total_seconds()
                ),
            }
            correlations.append(correlation)

        return correlations

    def apply_rules(
        self,
        anomaly: Anomaly,
        correlations: List[Dict]
    ) -> Optional[Dict]:
        """Apply rule-based RCA to determine root cause."""
        related_metrics = [anomaly.metric_type]
        for corr in correlations:
            if corr["device_id"] == anomaly.device_id:
                related_metrics.append(corr["metric_type"])

        related_metrics = list(set(related_metrics))

        for rule in self.RCA_RULES:
            condition_types = rule["conditions"]["metric_types"]

            # Check if any condition metric types are present
            if any(mt in related_metrics for mt in condition_types):
                pattern = rule["conditions"]["pattern"]

                if pattern == "high" and anomaly.z_score > 0:
                    return {
                        "root_cause": rule["root_cause"],
                        "confidence": rule["confidence"],
                        "method": "rule_based",
                    }
                elif pattern == "correlated" and len(correlations) > 0:
                    return {
                        "root_cause": rule["root_cause"],
                        "confidence": rule["confidence"],
                        "method": "rule_based",
                    }
                elif pattern == "all_high" and len(related_metrics) >= 3:
                    return {
                        "root_cause": rule["root_cause"],
                        "confidence": rule["confidence"] + 0.1,
                        "method": "rule_based",
                    }
                elif pattern == "low" and anomaly.z_score < 0:
                    return {
                        "root_cause": rule["root_cause"],
                        "confidence": rule["confidence"],
                        "method": "rule_based",
                    }

        return None

    def topology_analysis(
        self,
        db: Session,
        anomaly: Anomaly,
        time_window_minutes: int = 15
    ) -> Optional[Dict]:
        """Perform topology-based RCA."""
        start_time = anomaly.timestamp - timedelta(minutes=time_window_minutes)

        # Check if upstream devices have anomalies
        upstream_devices = self.get_upstream_devices(anomaly.device_id)

        if upstream_devices:
            upstream_anomalies = db.query(Anomaly).filter(
                Anomaly.timestamp >= start_time,
                Anomaly.timestamp <= anomaly.timestamp,
                Anomaly.device_id.in_(upstream_devices),
            ).all()

            if upstream_anomalies:
                affected_devices = list(set([a.device_id for a in upstream_anomalies]))
                return {
                    "root_cause": f"Upstream device(s) {', '.join(affected_devices)} experiencing issues",
                    "confidence": 0.85,
                    "method": "topology",
                    "related_devices": affected_devices,
                }

        # Check if downstream devices are affected
        related_devices = self.get_related_devices(anomaly.device_id)
        if related_devices:
            downstream_anomalies = db.query(Anomaly).filter(
                Anomaly.timestamp >= anomaly.timestamp,
                Anomaly.timestamp <= anomaly.timestamp + timedelta(minutes=time_window_minutes),
                Anomaly.device_id.in_(related_devices),
            ).all()

            if len(downstream_anomalies) >= 2:
                affected_devices = list(set([a.device_id for a in downstream_anomalies]))
                return {
                    "root_cause": f"Cascading failure affecting multiple downstream devices",
                    "confidence": 0.90,
                    "method": "topology",
                    "related_devices": affected_devices,
                }

        return None

    def perform_rca(self, db: Session, anomaly: Anomaly) -> RCAResult:
        """Perform comprehensive RCA for an anomaly."""
        # Check if RCA already exists
        existing_rca = db.query(RCAResult).filter(
            RCAResult.anomaly_id == anomaly.id
        ).first()

        if existing_rca:
            return existing_rca

        # Analyze correlations
        correlations = self.analyze_correlation(db, anomaly)

        # Try topology-based analysis first
        topology_result = self.topology_analysis(db, anomaly)
        if topology_result:
            rca_result = RCAResult(
                anomaly_id=anomaly.id,
                root_cause=topology_result["root_cause"],
                confidence_score=min(topology_result["confidence"], 1.0),
                related_devices=topology_result.get("related_devices", []),
                analysis_method=topology_result["method"],
            )
            db.add(rca_result)
            db.commit()
            return rca_result

        # Try rule-based analysis
        rule_result = self.apply_rules(anomaly, correlations)
        if rule_result:
            related_devices = [c["device_id"] for c in correlations]
            rca_result = RCAResult(
                anomaly_id=anomaly.id,
                root_cause=rule_result["root_cause"],
                confidence_score=min(rule_result["confidence"], 1.0),
                related_devices=related_devices,
                analysis_method=rule_result["method"],
            )
            db.add(rca_result)
            db.commit()
            return rca_result

        # Default correlation-based analysis
        if correlations:
            related_devices = list(set([c["device_id"] for c in correlations]))
            root_cause = f"Correlated anomalies detected on devices: {', '.join(related_devices)}"
            confidence = 0.6
        else:
            root_cause = f"Isolated anomaly on {anomaly.device_id} - {anomaly.metric_type}"
            confidence = 0.5

        rca_result = RCAResult(
            anomaly_id=anomaly.id,
            root_cause=root_cause,
            confidence_score=confidence,
            related_devices=related_devices if correlations else [],
            analysis_method="correlation",
        )
        db.add(rca_result)
        db.commit()
        return rca_result

    def get_rca_for_anomaly(self, db: Session, anomaly_id: int) -> Optional[RCAResult]:
        """Get RCA result for a specific anomaly."""
        return db.query(RCAResult).filter(
            RCAResult.anomaly_id == anomaly_id
        ).first()

    def get_network_health_score(self, db: Session, hours: int = 1) -> Dict:
        """Calculate overall network health score."""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)

        total_anomalies = db.query(Anomaly).filter(
            Anomaly.timestamp >= cutoff_time
        ).count()

        critical_anomalies = db.query(Anomaly).filter(
            Anomaly.timestamp >= cutoff_time,
            Anomaly.severity == "critical"
        ).count()

        high_anomalies = db.query(Anomaly).filter(
            Anomaly.timestamp >= cutoff_time,
            Anomaly.severity == "high"
        ).count()

        # Calculate health score (0-100)
        # Start at 100, deduct points for anomalies
        health_score = 100
        health_score -= critical_anomalies * 10
        health_score -= high_anomalies * 5
        health_score -= (total_anomalies - critical_anomalies - high_anomalies) * 1

        health_score = max(0, min(100, health_score))

        if health_score >= 90:
            status = "healthy"
        elif health_score >= 70:
            status = "warning"
        elif health_score >= 50:
            status = "degraded"
        else:
            status = "critical"

        return {
            "health_score": health_score,
            "status": status,
            "total_anomalies": total_anomalies,
            "critical_anomalies": critical_anomalies,
            "high_anomalies": high_anomalies,
            "time_window_hours": hours,
        }