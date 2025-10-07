# Buienradar Prometheus Exporter

A Prometheus exporter that scrapes rain forecast data from the Buienradar API and exposes it as metrics.

## Metrics

The exporter provides the following metrics:

- `buienradar_precipitation_forecast_mmh{lat, lon, name, offset_minutes}` - Precipitation forecast in mm/h for each time offset
- `buienradar_last_scrape_timestamp{lat, lon, name}` - Unix timestamp of last successful scrape
- `buienradar_scrape_success{lat, lon, name}` - Whether the last scrape was successful (1 = success, 0 = failure)
- `buienradar_scrape_errors_total{lat, lon, name}` - Total number of scrape errors

### Example Metrics Output

```
buienradar_precipitation_forecast_mmh{lat="50.84",lon="4.46",name="Brussels",offset_minutes="0"} 0.0
buienradar_precipitation_forecast_mmh{lat="50.84",lon="4.46",name="Brussels",offset_minutes="5"} 0.0
buienradar_precipitation_forecast_mmh{lat="50.84",lon="4.46",name="Brussels",offset_minutes="10"} 1.2
buienradar_precipitation_forecast_mmh{lat="52.37",lon="4.89",name="Amsterdam",offset_minutes="0"} 2.5
buienradar_last_scrape_timestamp{lat="50.84",lon="4.46",name="Brussels"} 1728345678
buienradar_scrape_success{lat="50.84",lon="4.46",name="Brussels"} 1
```

## Configuration

Create a `config.yaml` file with your locations:

```yaml
locations:
  - lat: 50.84
    lon: 4.46
    name: Brussels
  - lat: 52.37
    lon: 4.89
    name: Amsterdam

# Port for Prometheus metrics endpoint
port: 9090

# Scrape interval in seconds
scrape_interval: 300
```

## Running

### Local (non-containerized)

```bash
pip install -r requirements.txt
python exporter.py config.yaml
```

### Docker

```bash
# Build the image
make build

# Run with your config
docker run -p 9090:9090 -v $(pwd)/config.yaml:/config/config.yaml quay.io/jmelis/buienradar-exporter:latest
```

Or use the Makefile:

```bash
make run
```

### Building and Pushing

```bash
# Build only
make build

# Build and push to quay.io
make push

# Both
make all
```

## Prometheus Configuration

Add this to your `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'buienradar'
    static_configs:
      - targets: ['localhost:9090']
```

## About the Data

The exporter scrapes data from the Buienradar API which provides a 2-hour rain forecast in 5-minute intervals. The intensity value (0-255) is converted to mm/h using the formula: `10^((value-109)/32)`.
