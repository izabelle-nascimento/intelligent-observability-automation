
# Grafana Infrastructure Dashboard

## 1. Overview

The Intelligent Observability Automation project includes a Grafana dashboard to provide visual observability of the Linux laboratory infrastructure.

The dashboard uses Prometheus as its metrics data source and Prometheus Node Exporter to collect operating system metrics.

It complements the project's automation and decision-making capabilities by providing infrastructure visibility.

## 2. Monitoring Architecture

The current monitoring stack consists of:

- **Prometheus:** Collects and stores time-series metrics.
- **Node Exporter:** Exposes Linux host metrics.
- **Grafana:** Provides dashboards and visualizations.

### Data Flow

1. Node Exporter exposes Linux system metrics.
2. Prometheus periodically scrapes the metrics endpoint.
3. Grafana queries Prometheus.
4. Dashboard panels visualize infrastructure health and resource utilization.

## 3. Dashboard Panels

The dashboard is named:

`Intelligent Observability – Infrastructure Overview`

It currently includes six panels:

| Panel | Description |
|---|---|
| CPU Usage (%) | CPU utilization calculated from idle CPU time over a 5-minute window. |
| Memory Available (GiB) | Available system memory converted from bytes to GiB. |
| Disk Usage (%) | Root filesystem utilization, excluding temporary and overlay filesystems. |
| System Uptime | Time elapsed since the Linux host was last booted. |
| Network Traffic – Receive | Incoming network traffic in bits per second. |
| Node Exporter Availability | Prometheus scrape target availability, represented by UP or DOWN. |

## 4. PromQL Queries

### CPU Usage

```promql
100 * (1 - avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])))
```

### Memory Available

```promql
node_memory_MemAvailable_bytes / 1024^3
```

### Disk Usage

```promql
100 * (1 - (node_filesystem_avail_bytes{mountpoint="/",fstype!~"tmpfs|overlay"} / node_filesystem_size_bytes{mountpoint="/",fstype!~"tmpfs|overlay"}))
```

### System Uptime

```promql
time() - node_boot_time_seconds
```

### Network Receive

```promql
rate(node_network_receive_bytes_total{device!~"lo"}[5m]) * 8
```

### Network Transmit

```promql
rate(node_network_transmit_bytes_total{device!~"lo"}[5m]) * 8
```

### Node Exporter Availability

```promql
up{job="node"}
```

## 5. Thresholds and Visualization

The dashboard uses visual thresholds to help identify resource utilization conditions:

- CPU: 70% warning and 85% critical.
- Memory: Less than 1 GiB indicates a warning; less than 0.5 GiB indicates a critical condition.
- Disk: 70% warning and 85% critical.
- Node Exporter: UP indicates successful metric collection; DOWN indicates target unavailability.

## 6. Current Scope and Limitations

The Grafana dashboard currently monitors the Linux laboratory host through Prometheus and Node Exporter.

It is a complementary observability layer and is not yet connected to the Python Decision Engine, its incident decisions, remediation events, or audit logs.

The Zabbix-to-webhook event ingestion workflow is also planned and is not currently implemented.

## 7. Future Improvements

Potential future enhancements include:

- Visualizing Decision Engine decisions and execution outcomes.
- Exposing audit events as dashboard metrics.
- Monitoring remediation success and failure rates.
- Correlating infrastructure metrics with incident history.
- Integrating monitoring events with the planned webhook workflow.

