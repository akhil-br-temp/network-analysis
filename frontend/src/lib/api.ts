const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface Metric {
  id: number;
  timestamp: string;
  device_id: string;
  interface: string;
  bandwidth_in: number;
  bandwidth_out: number;
  packet_loss: number;
  latency: number;
}

export interface Anomaly {
  id: number;
  timestamp: string;
  device_id: string;
  interface: string;
  metric_type: string;
  severity: string;
  value: number;
  expected_value: number;
  z_score: number;
}

export interface RCAResult {
  id: number;
  anomaly_id: number;
  root_cause: string;
  confidence_score: number;
  related_devices: string[];
  analysis_method: string;
  created_at: string;
  anomaly?: {
    device_id: string;
    interface: string;
    metric_type: string;
    severity: string;
    timestamp: string;
  };
}

export interface HealthStatus {
  health_score: number;
  status: string;
  total_anomalies: number;
  critical_anomalies: number;
  high_anomalies: number;
  time_window_hours: number;
}

export interface MetricsSummary {
  avg_bandwidth_in: number;
  avg_bandwidth_out: number;
  avg_packet_loss: number;
  avg_latency: number;
  max_bandwidth_in: number;
  max_bandwidth_out: number;
  max_packet_loss: number;
  max_latency: number;
  total_records: number;
}

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  private async fetch<T>(endpoint: string, options?: RequestInit): Promise<T> {
    const response = await fetch(`${this.baseUrl}${endpoint}`, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options?.headers,
      },
    });

    if (!response.ok) {
      throw new Error(`API Error: ${response.statusText}`);
    }

    return response.json();
  }

  // Metrics endpoints
  async getMetrics(params?: {
    device_id?: string;
    interface?: string;
    hours?: number;
    limit?: number;
  }): Promise<{ count: number; metrics: Metric[] }> {
    const queryParams = new URLSearchParams();
    if (params?.device_id) queryParams.append('device_id', params.device_id);
    if (params?.interface) queryParams.append('interface', params.interface);
    if (params?.hours) queryParams.append('hours', params.hours.toString());
    if (params?.limit) queryParams.append('limit', params.limit.toString());

    return this.fetch(`/metrics/?${queryParams.toString()}`);
  }

  async getDevices(): Promise<{ devices: string[] }> {
    return this.fetch('/metrics/devices');
  }

  async getInterfaces(deviceId: string): Promise<{ device_id: string; interfaces: string[] }> {
    return this.fetch(`/metrics/interfaces/${deviceId}`);
  }

  async getMetricsSummary(params?: {
    device_id?: string;
    hours?: number;
  }): Promise<{ device_id: string | null; time_window_hours: number; summary: MetricsSummary }> {
    const queryParams = new URLSearchParams();
    if (params?.device_id) queryParams.append('device_id', params.device_id);
    if (params?.hours) queryParams.append('hours', params.hours.toString());

    return this.fetch(`/metrics/summary?${queryParams.toString()}`);
  }

  async getDeviceMetrics(
    deviceId: string,
    params?: { hours?: number; limit?: number }
  ): Promise<{ device_id: string; count: number; metrics: Metric[] }> {
    const queryParams = new URLSearchParams();
    if (params?.hours) queryParams.append('hours', params.hours.toString());
    if (params?.limit) queryParams.append('limit', params.limit.toString());

    return this.fetch(`/metrics/${deviceId}?${queryParams.toString()}`);
  }

  // Anomalies endpoints
  async getAnomalies(params?: {
    device_id?: string;
    severity?: string;
    metric_type?: string;
    hours?: number;
    limit?: number;
  }): Promise<{ count: number; anomalies: Anomaly[] }> {
    const queryParams = new URLSearchParams();
    if (params?.device_id) queryParams.append('device_id', params.device_id);
    if (params?.severity) queryParams.append('severity', params.severity);
    if (params?.metric_type) queryParams.append('metric_type', params.metric_type);
    if (params?.hours) queryParams.append('hours', params.hours.toString());
    if (params?.limit) queryParams.append('limit', params.limit.toString());

    return this.fetch(`/anomalies/?${queryParams.toString()}`);
  }

  async getAnomalySummary(hours?: number): Promise<{
    total_anomalies: number;
    by_severity: Record<string, number>;
    by_metric_type: Record<string, number>;
    by_device: Record<string, number>;
  }> {
    const queryParams = new URLSearchParams();
    if (hours) queryParams.append('hours', hours.toString());

    return this.fetch(`/anomalies/summary?${queryParams.toString()}`);
  }

  async getAnomaly(id: number): Promise<Anomaly> {
    return this.fetch(`/anomalies/${id}`);
  }

  async getDeviceAnomalies(
    deviceId: string,
    params?: { hours?: number; limit?: number }
  ): Promise<{ device_id: string; count: number; anomalies: Anomaly[] }> {
    const queryParams = new URLSearchParams();
    if (params?.hours) queryParams.append('hours', params.hours.toString());
    if (params?.limit) queryParams.append('limit', params.limit.toString());

    return this.fetch(`/anomalies/device/${deviceId}?${queryParams.toString()}`);
  }

  async getTopDevices(hours?: number, limit?: number): Promise<{
    time_window_hours: number;
    top_devices: Array<{ device_id: string; anomaly_count: number }>;
  }> {
    const queryParams = new URLSearchParams();
    if (hours) queryParams.append('hours', hours.toString());
    if (limit) queryParams.append('limit', limit.toString());

    return this.fetch(`/anomalies/top-devices?${queryParams.toString()}`);
  }

  // RCA endpoints
  async getRCAForAnomaly(anomalyId: number): Promise<RCAResult> {
    return this.fetch(`/rca/${anomalyId}`);
  }

  async analyzeAnomaly(anomalyId: number): Promise<RCAResult> {
    return this.fetch(`/rca/${anomalyId}/analyze`, { method: 'POST' });
  }

  async getRCAResults(params?: {
    hours?: number;
    min_confidence?: number;
    limit?: number;
  }): Promise<{ count: number; rca_results: RCAResult[] }> {
    const queryParams = new URLSearchParams();
    if (params?.hours) queryParams.append('hours', params.hours.toString());
    if (params?.min_confidence) queryParams.append('min_confidence', params.min_confidence.toString());
    if (params?.limit) queryParams.append('limit', params.limit.toString());

    return this.fetch(`/rca/?${queryParams.toString()}`);
  }

  async getNetworkHealth(hours?: number): Promise<HealthStatus> {
    const queryParams = new URLSearchParams();
    if (hours) queryParams.append('hours', hours.toString());

    return this.fetch(`/rca/health?${queryParams.toString()}`);
  }

  async getTopRootCauses(hours?: number, limit?: number): Promise<{
    time_window_hours: number;
    top_root_causes: Array<{
      root_cause: string;
      analysis_method: string;
      count: number;
      avg_confidence: number;
    }>;
  }> {
    const queryParams = new URLSearchParams();
    if (hours) queryParams.append('hours', hours.toString());
    if (limit) queryParams.append('limit', limit.toString());

    return this.fetch(`/rca/top-causes?${queryParams.toString()}`);
  }

  // Health check
  async healthCheck(): Promise<{
    status: string;
    database: string;
    metrics_count: number;
    anomalies_count: number;
  }> {
    return this.fetch('/health');
  }
}

export const api = new ApiClient();