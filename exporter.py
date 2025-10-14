#!/usr/bin/env python3
"""
Buienradar Prometheus Exporter
Scrapes rain forecast data from Buienradar API and exposes it as Prometheus metrics
"""

import time
import logging
import sys
from typing import List, Dict
import yaml
import requests
from prometheus_client import start_http_server, Gauge, Counter, Info
from prometheus_client.core import REGISTRY

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Prometheus metrics
precipitation_forecast = Gauge(
    'buienradar_precipitation_forecast_mmh',
    'Precipitation forecast in mm/h',
    ['lat', 'lon', 'name', 'offset_minutes']
)

last_scrape_timestamp = Gauge(
    'buienradar_last_scrape_timestamp',
    'Timestamp of last successful scrape',
    ['lat', 'lon', 'name']
)

scrape_success = Gauge(
    'buienradar_scrape_success',
    'Whether the last scrape was successful',
    ['lat', 'lon', 'name']
)

scrape_errors_total = Counter(
    'buienradar_scrape_errors_total',
    'Total number of scrape errors',
    ['lat', 'lon', 'name']
)

# Track locations that are permanently disabled (outside NL/BE)
permanently_failed_locations = set()


def load_config(config_path: str) -> Dict:
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        logger.info(f"Loaded configuration from {config_path}")
        return config
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        sys.exit(1)


def intensity_to_mmh(intensity: int) -> float:
    """
    Convert Buienradar intensity value (0-255) to mm/h
    Formula: 10^((value-109)/32)
    """
    if intensity == 0:
        return 0.0
    return pow(10, (intensity - 109) / 32)


def scrape_location(lat: float, lon: float, name: str = "") -> None:
    """
    Scrape rain forecast data for a single location
    """
    url = f"https://gpsgadget.buienradar.nl/data/raintext/?lat={lat}&lon={lon}"

    try:
        logger.info(f"Scraping data for {name} ({lat}, {lon})")
        response = requests.get(url, timeout=10)

        # Check for "location outside NL/BE" error before raising status
        if response.status_code == 404 and "location must be inside the Netherlands or Belgium" in response.text:
            location_key = (lat, lon)
            permanently_failed_locations.add(location_key)
            logger.error(f"Location {name} ({lat}, {lon}) is outside Netherlands/Belgium - permanently disabling")
            scrape_success.labels(lat=str(lat), lon=str(lon), name=name).set(0)
            scrape_errors_total.labels(lat=str(lat), lon=str(lon), name=name).inc()
            return

        response.raise_for_status()

        lines = response.text.strip().split('\n')

        for line in lines:
            if '|' not in line:
                continue

            parts = line.split('|')
            if len(parts) != 2:
                continue

            intensity_str, time_str = parts

            try:
                intensity = int(intensity_str)
                mmh = intensity_to_mmh(intensity)

                # Parse time to calculate offset in minutes
                # Time format is HH:MM
                hour, minute = map(int, time_str.split(':'))

                # Calculate offset from first entry (which should be current time + 0 mins)
                # Since entries are every 5 minutes, we can calculate offset based on line position
                offset = lines.index(line) * 5

                # Set the metric
                precipitation_forecast.labels(
                    lat=str(lat),
                    lon=str(lon),
                    name=name,
                    offset_minutes=str(offset)
                ).set(mmh)

            except ValueError as e:
                logger.warning(f"Failed to parse line '{line}': {e}")
                continue

        # Update success metrics
        scrape_success.labels(lat=str(lat), lon=str(lon), name=name).set(1)
        last_scrape_timestamp.labels(lat=str(lat), lon=str(lon), name=name).set(time.time())
        logger.info(f"Successfully scraped data for {name} ({lat}, {lon})")

    except Exception as e:
        logger.error(f"Failed to scrape {name} ({lat}, {lon}): {e}")
        scrape_success.labels(lat=str(lat), lon=str(lon), name=name).set(0)
        scrape_errors_total.labels(lat=str(lat), lon=str(lon), name=name).inc()


def scrape_all_locations(locations: List[Dict]) -> None:
    """Scrape all configured locations"""
    for location in locations:
        lat = location['lat']
        lon = location['lon']
        name = location.get('name', f"{lat},{lon}")

        # Skip permanently failed locations
        location_key = (lat, lon)
        if location_key in permanently_failed_locations:
            logger.debug(f"Skipping permanently failed location {name} ({lat}, {lon})")
            continue

        scrape_location(lat, lon, name)


def main():
    """Main function"""
    config_path = sys.argv[1] if len(sys.argv) > 1 else '/config/config.yaml'
    locations_path = '/config/locations/config.yaml'

    config = load_config(config_path)
    port = config.get('port', 9090)
    scrape_interval = config.get('scrape_interval', 300)

    # Load locations from separate file
    locations_config = load_config(locations_path)
    locations = locations_config.get('locations', [])

    if not locations:
        logger.error("No locations configured in locations config file")
        sys.exit(1)

    logger.info(f"Starting Buienradar exporter on port {port}")
    logger.info(f"Scrape interval: {scrape_interval} seconds")
    logger.info(f"Monitoring {len(locations)} location(s)")

    # Start Prometheus HTTP server
    start_http_server(port)

    # Main scraping loop
    while True:
        try:
            scrape_all_locations(locations)
        except Exception as e:
            logger.error(f"Error in scrape loop: {e}")

        time.sleep(scrape_interval)


if __name__ == '__main__':
    main()
