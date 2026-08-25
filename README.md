# Weather Monitor

A small Python utility that retrieves multi-location daily forecast data from Open-Meteo, identifies notable weather conditions and high-wind events, groups consecutive events, and prints a readable CLI report.

## Why this exists

The original prototype was built to reduce repetitive manual weather checks across multiple locations. This public version has been sanitized for portfolio use and contains only neutral demo locations.

## Features

- Monitors multiple configured locations
- Uses the Open-Meteo forecast API
- Maps weather codes into readable conditions
- Flags selected severe or disruptive conditions
- Flags wind gusts at or above a configurable threshold
- Groups matching events across consecutive forecast days
- Continues processing other locations if one request fails
- Produces a compact command-line report

## Current limitations

Version 1 uses daily aggregate forecast data. It does **not** currently ingest active weather watches/warnings or analyze hourly forecast conditions.

## Requirements

- Python 3.10+
- `requests`

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run

```bash
python weather_monitor.py
```

## Configuration

The main values intended for easy editing are near the top of `weather_monitor.py`:

- `FORECAST_DAYS`
- `HIGH_WIND_MPH`
- `REQUEST_TIMEOUT_SECONDS`
- `SITES`

## Project roadmap

- Add active weather alert ingestion
- Add hourly condition analysis
- Move configuration into a separate file
- Add structured JSON output
- Add logging
- Add automated tests
- Add a browser-based dashboard
- Add scheduled execution / notification integrations

## Privacy note

The locations in this repository are demonstration locations only and are not intended to represent any private, proprietary, or employer infrastructure.
