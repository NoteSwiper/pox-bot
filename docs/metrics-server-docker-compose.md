# Telemetry services with Docker Compose

pox-bot can export traces and metrics over OTLP/gRPC, expose a Prometheus
scrape endpoint, and send logs to Loki. A typical stack uses:

- **Prometheus** to scrape and store metrics.
- **Grafana** to query and visualize metrics, logs, and traces.
- **OpenTelemetry Collector** to receive and route OTLP data.
- **Loki** to store logs sent by the bot.
- **Tempo** to store traces forwarded by the collector.
- **Node Exporter**, optionally, to collect host metrics.

## Prerequisites

The example uses Linux host networking, so services share the host's ports.
On Docker Desktop, host networking requires explicit platform support and
configuration; adapt networking and host mounts for your environment.
The bot is assumed to run on the same host.

This is a Compose layout example, not a complete deployment bundle. Create
the following configuration files relative to the Compose file before starting:

| File | Required configuration |
| --- | --- |
| `prometheus/prometheus.yml` | Scrape the bot on port `8001` and, optionally, Node Exporter on `9100`. |
| `otel-collector-config.yaml` | Receive OTLP/gRPC on port `4317` and export traces to Tempo, for example on `4319`. Configure a metrics pipeline if OTLP metrics are enabled. |
| `loki/local-config.yaml` | Listen on port `3100` and store data under `/loki`. |
| `tempo/tempo-local.yaml` | Store data under `/var/tempo` and use an OTLP receiver port distinct from the collector's, such as `4319`. |

Use the configuration documentation for your chosen
[Collector](https://opentelemetry.io/docs/collector/configuration/),
[Loki](https://grafana.com/docs/loki/latest/configure/), and
[Tempo](https://grafana.com/docs/tempo/latest/configuration/) versions.
The example uses `latest` image tags for illustration; pin versions for a
repeatable deployment.

## Compose example

Save this as `docker-compose.yml` in your telemetry deployment directory:

```yaml
services:
  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus
    restart: unless-stopped
    network_mode: host
    volumes:
      - ./prometheus/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus-data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'

  grafana:
    image: grafana/grafana-oss:latest
    container_name: grafana
    restart: unless-stopped
    network_mode: host
    environment:
      - GF_SERVER_HTTP_PORT=3001
    volumes:
      - grafana-data:/var/lib/grafana

  node-exporter:
    image: prom/node-exporter:latest
    container_name: node-exporter
    restart: unless-stopped
    network_mode: host
    pid: host
    volumes:
      - /:/host:ro,rslave
    command:
      - --path.rootfs=/host

  otel-collector:
    image: otel/opentelemetry-collector-contrib:latest
    container_name: otel-collector
    restart: unless-stopped
    network_mode: host
    volumes:
      - ./otel-collector-config.yaml:/etc/otel-collector-config.yaml:ro
    command:
      - --config=/etc/otel-collector-config.yaml

  loki:
    image: grafana/loki:latest
    container_name: loki
    restart: unless-stopped
    network_mode: host
    volumes:
      - loki-data:/loki
      - ./loki/local-config.yaml:/etc/loki/local-config.yaml:ro
    command: -config.file=/etc/loki/local-config.yaml

  tempo:
    image: grafana/tempo:latest
    container_name: tempo
    restart: unless-stopped
    network_mode: host
    volumes:
      - ./tempo/tempo-local.yaml:/etc/tempo/tempo-local.yaml:ro
      - tempo-data:/var/tempo
    command:
      - '-config.file=/etc/tempo/tempo-local.yaml'

volumes:
  prometheus-data:
  grafana-data:
  loki-data:
  tempo-data:
```

## Bot configuration

For a bot running on the same host, use these environment variables:

```dotenv
POXBOT_TRACE_ENABLED=true
POXBOT_TRACE_OPENTELEMETRY_ENDPOINT=http://127.0.0.1:4317
POXBOT_TRACE_INSECURE=true
POXBOT_TRACE_LOKI_URL=http://127.0.0.1:3100/loki/api/v1/push
POXBOT_TRACE_PROMETHEUS_HOST=127.0.0.1
POXBOT_TRACE_PROMETHEUS_SERVER_PORT=8001
```

For a bot in another container or on another host, adjust endpoint addresses
and the metrics bind address to match the network layout. See
[the configuration reference](bot-environment-variables.md#telemetry).

A minimal `prometheus/prometheus.yml` for the host-networked example is:

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: pox-bot
    static_configs:
      - targets: ['127.0.0.1:8001']
  - job_name: node
    static_configs:
      - targets: ['127.0.0.1:9100']
```

The bot exports metrics through both OTLP and Prometheus when both are
configured. Choose an ingestion route deliberately to avoid duplicating the
same series in a shared metrics backend.

## Start and inspect

After creating all referenced configuration files, run:

```shell
docker compose config
docker compose up -d
docker compose ps
docker compose logs --tail 100 otel-collector
```

With the bot running, check its metrics endpoint at
`http://127.0.0.1:8001/metrics` and open Grafana at `http://127.0.0.1:3001`.
Add Prometheus, Loki, and Tempo as Grafana data sources using the endpoints
configured for those services. Tempo's query endpoint is configured separately
from its OTLP receiver.
