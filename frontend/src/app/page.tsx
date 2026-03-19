'use client'

import { useEffect, useState } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Badge } from '@/components/ui/badge'
import {
    Activity,
    AlertTriangle,
    Network,
    TrendingUp,
    Server,
    Wifi
} from 'lucide-react'
import { api, HealthStatus, Anomaly, Metric } from '@/lib/api'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts'

export default function Dashboard() {
    const [health, setHealth] = useState<HealthStatus | null>(null)
    const [anomalies, setAnomalies] = useState<Anomaly[]>([])
    const [recentMetrics, setRecentMetrics] = useState<Metric[]>([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        const fetchData = async () => {
            try {
                const [healthData, anomaliesData, metricsData] = await Promise.all([
                    api.getNetworkHealth(24),
                    api.getAnomalies({ hours: 24, limit: 10 }),
                    api.getMetrics({ hours: 1, limit: 100 })
                ])
                setHealth(healthData)
                setAnomalies(anomaliesData.anomalies)
                setRecentMetrics(metricsData.metrics)
            } catch (error) {
                console.error('Error fetching data:', error)
            } finally {
                setLoading(false)
            }
        }

        fetchData()
        const interval = setInterval(fetchData, 30000) // Refresh every 30 seconds

        return () => clearInterval(interval)
    }, [])

    const getSeverityColor = (severity: string) => {
        switch (severity) {
            case 'critical': return 'bg-red-500'
            case 'high': return 'bg-orange-500'
            case 'medium': return 'bg-yellow-500'
            case 'low': return 'bg-blue-500'
            default: return 'bg-gray-500'
        }
    }

    const getHealthStatusColor = (status: string) => {
        switch (status) {
            case 'healthy': return 'text-green-500'
            case 'warning': return 'text-yellow-500'
            case 'degraded': return 'text-orange-500'
            case 'critical': return 'text-red-500'
            default: return 'text-gray-500'
        }
    }

    if (loading) {
        return (
            <div className="flex items-center justify-center min-h-screen">
                <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-primary"></div>
            </div>
        )
    }

    // Prepare chart data
    const chartData = recentMetrics.slice(-50).map((m: Metric) => ({
        time: new Date(m.timestamp).toLocaleTimeString(),
        bandwidth_in: m.bandwidth_in,
        bandwidth_out: m.bandwidth_out,
        latency: m.latency,
        packet_loss: m.packet_loss
    }))

    const anomaliesBySeverity = {
        critical: anomalies.filter((a: Anomaly) => a.severity === 'critical').length,
        high: anomalies.filter((a: Anomaly) => a.severity === 'high').length,
        medium: anomalies.filter((a: Anomaly) => a.severity === 'medium').length,
        low: anomalies.filter((a: Anomaly) => a.severity === 'low').length
    }

    const severityChartData = Object.entries(anomaliesBySeverity).map(([severity, count]) => ({
        severity,
        count
    }))

    return (
        <div className="min-h-screen bg-background">
            {/* Header */}
            <header className="border-b">
                <div className="container mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-4">
                            <Network className="h-8 w-8 text-primary" />
                            <div>
                                <h1 className="text-2xl font-bold">Network Traffic Analysis</h1>
                                <p className="text-muted-foreground">Anomaly Detection & Root Cause Analysis</p>
                            </div>
                        </div>
                        <div className="flex items-center space-x-4">
                            <Badge variant="outline" className="flex items-center gap-2">
                                <Activity className="h-4 w-4" />
                                Live
                            </Badge>
                        </div>
                    </div>
                </div>
            </header>

            <main className="container mx-auto px-4 py-8">
                {/* Health Status Cards */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Network Health</CardTitle>
                            <Activity className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className={`text-2xl font-bold ${getHealthStatusColor(health?.status || 'unknown')}`}>
                                {health?.status?.toUpperCase() || 'UNKNOWN'}
                            </div>
                            <p className="text-xs text-muted-foreground">
                                Score: {health?.health_score || 0}/100
                            </p>
                        </CardContent>
                    </Card>

                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Total Anomalies</CardTitle>
                            <AlertTriangle className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">{health?.total_anomalies || 0}</div>
                            <p className="text-xs text-muted-foreground">
                                {health?.critical_anomalies || 0} critical, {health?.high_anomalies || 0} high
                            </p>
                        </CardContent>
                    </Card>

                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Active Devices</CardTitle>
                            <Server className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">8</div>
                            <p className="text-xs text-muted-foreground">
                                All systems monitored
                            </p>
                        </CardContent>
                    </Card>

                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Avg Latency</CardTitle>
                            <Wifi className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">
                                {recentMetrics.length > 0
                                    ? (recentMetrics.reduce((acc: number, m: Metric) => acc + m.latency, 0) / recentMetrics.length).toFixed(1)
                                    : 0} ms
                            </div>
                            <p className="text-xs text-muted-foreground">
                                Last hour average
                            </p>
                        </CardContent>
                    </Card>
                </div>

                {/* Charts and Tables */}
                <Tabs defaultValue="overview" className="space-y-6">
                    <TabsList>
                        <TabsTrigger value="overview">Overview</TabsTrigger>
                        <TabsTrigger value="anomalies">Recent Anomalies</TabsTrigger>
                        <TabsTrigger value="metrics">Metrics</TabsTrigger>
                    </TabsList>

                    <TabsContent value="overview" className="space-y-6">
                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                            {/* Bandwidth Chart */}
                            <Card>
                                <CardHeader>
                                    <CardTitle>Bandwidth Usage</CardTitle>
                                    <CardDescription>In/Out bandwidth over time</CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <ResponsiveContainer width="100%" height={300}>
                                        <LineChart data={chartData}>
                                            <CartesianGrid strokeDasharray="3 3" />
                                            <XAxis dataKey="time" fontSize={12} />
                                            <YAxis fontSize={12} />
                                            <Tooltip />
                                            <Line
                                                type="monotone"
                                                dataKey="bandwidth_in"
                                                stroke="#8884d8"
                                                name="Bandwidth In (Mbps)"
                                                strokeWidth={2}
                                            />
                                            <Line
                                                type="monotone"
                                                dataKey="bandwidth_out"
                                                stroke="#82ca9d"
                                                name="Bandwidth Out (Mbps)"
                                                strokeWidth={2}
                                            />
                                        </LineChart>
                                    </ResponsiveContainer>
                                </CardContent>
                            </Card>

                            {/* Latency Chart */}
                            <Card>
                                <CardHeader>
                                    <CardTitle>Latency</CardTitle>
                                    <CardDescription>Network latency over time</CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <ResponsiveContainer width="100%" height={300}>
                                        <LineChart data={chartData}>
                                            <CartesianGrid strokeDasharray="3 3" />
                                            <XAxis dataKey="time" fontSize={12} />
                                            <YAxis fontSize={12} />
                                            <Tooltip />
                                            <Line
                                                type="monotone"
                                                dataKey="latency"
                                                stroke="#ff7300"
                                                name="Latency (ms)"
                                                strokeWidth={2}
                                            />
                                        </LineChart>
                                    </ResponsiveContainer>
                                </CardContent>
                            </Card>

                            {/* Anomalies by Severity */}
                            <Card>
                                <CardHeader>
                                    <CardTitle>Anomalies by Severity</CardTitle>
                                    <CardDescription>Distribution of anomaly severity levels</CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <ResponsiveContainer width="100%" height={300}>
                                        <BarChart data={severityChartData}>
                                            <CartesianGrid strokeDasharray="3 3" />
                                            <XAxis dataKey="severity" fontSize={12} />
                                            <YAxis fontSize={12} />
                                            <Tooltip />
                                            <Bar dataKey="count" fill="#8884d8" />
                                        </BarChart>
                                    </ResponsiveContainer>
                                </CardContent>
                            </Card>

                            {/* Packet Loss */}
                            <Card>
                                <CardHeader>
                                    <CardTitle>Packet Loss</CardTitle>
                                    <CardDescription>Packet loss percentage over time</CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <ResponsiveContainer width="100%" height={300}>
                                        <LineChart data={chartData}>
                                            <CartesianGrid strokeDasharray="3 3" />
                                            <XAxis dataKey="time" fontSize={12} />
                                            <YAxis fontSize={12} />
                                            <Tooltip />
                                            <Line
                                                type="monotone"
                                                dataKey="packet_loss"
                                                stroke="#ff0000"
                                                name="Packet Loss (%)"
                                                strokeWidth={2}
                                            />
                                        </LineChart>
                                    </ResponsiveContainer>
                                </CardContent>
                            </Card>
                        </div>
                    </TabsContent>

                    <TabsContent value="anomalies">
                        <Card>
                            <CardHeader>
                                <CardTitle>Recent Anomalies</CardTitle>
                                <CardDescription>Latest detected anomalies in the network</CardDescription>
                            </CardHeader>
                            <CardContent>
                                <div className="space-y-4">
                                    {anomalies.length === 0 ? (
                                        <p className="text-center text-muted-foreground py-8">No anomalies detected</p>
                                    ) : (
                                        anomalies.map((anomaly: Anomaly) => (
                                            <div key={anomaly.id} className="flex items-center justify-between p-4 border rounded-lg">
                                                <div className="flex items-center space-x-4">
                                                    <div className={`w-3 h-3 rounded-full ${getSeverityColor(anomaly.severity)}`}></div>
                                                    <div>
                                                        <p className="font-medium">{anomaly.device_id} - {anomaly.interface}</p>
                                                        <p className="text-sm text-muted-foreground">
                                                            {anomaly.metric_type}: {anomaly.value.toFixed(2)} (expected: {anomaly.expected_value.toFixed(2)})
                                                        </p>
                                                    </div>
                                                </div>
                                                <div className="text-right">
                                                    <Badge variant={anomaly.severity === 'critical' ? 'destructive' : 'secondary'}>
                                                        {anomaly.severity}
                                                    </Badge>
                                                    <p className="text-xs text-muted-foreground mt-1">
                                                        {new Date(anomaly.timestamp).toLocaleString()}
                                                    </p>
                                                </div>
                                            </div>
                                        ))
                                    )}
                                </div>
                            </CardContent>
                        </Card>
                    </TabsContent>

                    <TabsContent value="metrics">
                        <Card>
                            <CardHeader>
                                <CardTitle>Recent Metrics</CardTitle>
                                <CardDescription>Latest network metrics from all devices</CardDescription>
                            </CardHeader>
                            <CardContent>
                                <div className="overflow-x-auto">
                                    <table className="w-full">
                                        <thead>
                                            <tr className="border-b">
                                                <th className="text-left p-2">Time</th>
                                                <th className="text-left p-2">Device</th>
                                                <th className="text-left p-2">Interface</th>
                                                <th className="text-right p-2">BW In</th>
                                                <th className="text-right p-2">BW Out</th>
                                                <th className="text-right p-2">Latency</th>
                                                <th className="text-right p-2">Loss</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            {recentMetrics.slice(0, 20).map((metric: Metric) => (
                                                <tr key={metric.id} className="border-b hover:bg-muted/50">
                                                    <td className="p-2 text-sm">
                                                        {new Date(metric.timestamp).toLocaleTimeString()}
                                                    </td>
                                                    <td className="p-2 text-sm">{metric.device_id}</td>
                                                    <td className="p-2 text-sm">{metric.interface}</td>
                                                    <td className="p-2 text-sm text-right">{metric.bandwidth_in.toFixed(1)} Mbps</td>
                                                    <td className="p-2 text-sm text-right">{metric.bandwidth_out.toFixed(1)} Mbps</td>
                                                    <td className="p-2 text-sm text-right">{metric.latency.toFixed(1)} ms</td>
                                                    <td className="p-2 text-sm text-right">{metric.packet_loss.toFixed(2)}%</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </CardContent>
                        </Card>
                    </TabsContent>
                </Tabs>
            </main>
        </div>
    )
}