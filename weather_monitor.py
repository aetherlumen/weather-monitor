from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

import requests
from requests import Session
from requests.exceptions import RequestException


# =========================================================
# CONFIGURATION
# =========================================================

FORECAST_DAYS = 10
HIGH_WIND_MPH = 45
REQUEST_TIMEOUT_SECONDS = 15

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Public demo locations only.
# >>> EDIT: Add/remove demo locations here as needed. <<<
SITES: dict[str, tuple[float, float]] = {
    "Seattle, WA": (47.6062, -122.3321),
    "Denver, CO": (39.7392, -104.9903),
    "Dallas, TX": (32.7767, -96.7970),
    "Chicago, IL": (41.8781, -87.6298),
    "New York, NY": (40.7128, -74.0060),
    "London, UK": (51.5072, -0.1276),
    "Tokyo, Japan": (35.6762, 139.6503),
}


# =========================================================
# WEATHER CLASSIFICATION
# =========================================================

@dataclass(frozen=True)
class WeatherCondition:
    label: str
    emoji: str
    notable: bool = False


WEATHER_CODES: dict[int, WeatherCondition] = {
    0: WeatherCondition("Clear", "☀️"),
    1: WeatherCondition("Mainly clear", "🌤️"),
    2: WeatherCondition("Partly cloudy", "⛅"),
    3: WeatherCondition("Cloudy", "☁️"),
    45: WeatherCondition("Fog", "🌫️"),
    48: WeatherCondition("Freezing fog", "🌫️", True),
    51: WeatherCondition("Light drizzle", "🌦️"),
    53: WeatherCondition("Drizzle", "🌦️"),
    55: WeatherCondition("Heavy drizzle", "🌦️"),
    56: WeatherCondition("Freezing drizzle", "🧊", True),
    57: WeatherCondition("Heavy freezing drizzle", "🧊", True),
    61: WeatherCondition("Light rain", "🌧️"),
    63: WeatherCondition("Rain", "🌧️"),
    65: WeatherCondition("Heavy rain", "🌧️", True),
    66: WeatherCondition("Freezing rain", "🧊", True),
    67: WeatherCondition("Heavy freezing rain", "🧊", True),
    71: WeatherCondition("Light snow", "🌨️"),
    73: WeatherCondition("Snow", "🌨️"),
    75: WeatherCondition("Heavy snow", "❄️", True),
    77: WeatherCondition("Snow grains", "🌨️"),
    80: WeatherCondition("Rain showers", "🌧️"),
    81: WeatherCondition("Heavy rain showers", "🌧️", True),
    82: WeatherCondition("Violent rain showers", "🌧️", True),
    85: WeatherCondition("Snow showers", "🌨️"),
    86: WeatherCondition("Heavy snow showers", "❄️", True),
    95: WeatherCondition("Thunderstorms", "⛈️", True),
    96: WeatherCondition("Thunderstorms with hail", "⛈️", True),
    99: WeatherCondition("Severe thunderstorms with hail", "⛈️", True),
}

UNKNOWN_CONDITION = WeatherCondition("Unknown weather event", "⚠️", True)


# =========================================================
# DATA MODELS
# =========================================================

@dataclass
class WeatherEvent:
    index: int
    start_date: str
    end_date: str
    end_index: int
    label: str


# =========================================================
# API / DATA ACCESS
# =========================================================

def create_session() -> Session:
    """Create a reusable HTTP session for forecast requests."""
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Aether-Weather-Monitor/1.0",
            "Accept": "application/json",
        }
    )
    return session


def fetch_forecast(
    session: Session,
    latitude: float,
    longitude: float,
) -> dict:
    """Fetch daily forecast data from Open-Meteo."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": "weather_code,wind_gusts_10m_max",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "forecast_days": FORECAST_DAYS,
        "timezone": "auto",
    }

    response = session.get(
        OPEN_METEO_FORECAST_URL,
        params=params,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()


# =========================================================
# TRANSFORM / ANALYSIS
# =========================================================

def format_date(date_text: str) -> str:
    """Convert YYYY-MM-DD into MM/DD."""
    return datetime.strptime(date_text, "%Y-%m-%d").strftime("%m/%d")


def get_condition(code: int) -> WeatherCondition:
    """Translate an Open-Meteo weather code into a readable condition."""
    return WEATHER_CODES.get(code, UNKNOWN_CONDITION)


def group_events(events: Iterable[WeatherEvent]) -> list[WeatherEvent]:
    """Merge matching events that occur on consecutive forecast days."""
    events = list(events)

    if not events:
        return []

    grouped: list[WeatherEvent] = []
    current = events[0]

    for event in events[1:]:
        same_event = event.label == current.label
        next_day = event.index == current.end_index + 1

        if same_event and next_day:
            current.end_date = event.end_date
            current.end_index = event.end_index
        else:
            grouped.append(current)
            current = event

    grouped.append(current)
    return grouped


def find_notable_events(daily: dict) -> list[WeatherEvent]:
    """Identify notable weather conditions and high-wind events."""
    notable_events: list[WeatherEvent] = []

    for index in range(1, len(daily["time"])):
        date = format_date(daily["time"][index])
        condition = get_condition(daily["weather_code"][index])

        if condition.notable:
            notable_events.append(
                WeatherEvent(
                    index=index,
                    start_date=date,
                    end_date=date,
                    end_index=index,
                    label=f"{condition.emoji} {condition.label}",
                )
            )

        wind_gust = daily["wind_gusts_10m_max"][index]

        if wind_gust is not None and wind_gust >= HIGH_WIND_MPH:
            notable_events.append(
                WeatherEvent(
                    index=index,
                    start_date=date,
                    end_date=date,
                    end_index=index,
                    label=f"💨 High wind gusts {round(wind_gust)} mph",
                )
            )

    notable_events.sort(key=lambda event: (event.index, event.label))
    return group_events(notable_events)


def format_event(event: WeatherEvent) -> str:
    """Format one grouped event for the final report."""
    if event.start_date == event.end_date:
        return f"{event.label} {event.start_date}"

    return f"{event.label} {event.start_date} - {event.end_date}"


def summarize_site(
    session: Session,
    site_name: str,
    latitude: float,
    longitude: float,
) -> str:
    """Create one human-readable forecast summary."""
    data = fetch_forecast(session, latitude, longitude)
    daily = data["daily"]

    today_condition = get_condition(daily["weather_code"][0])
    upcoming_events = find_notable_events(daily)

    summary = (
        f"{site_name}: "
        f"{today_condition.emoji} {today_condition.label} today"
    )

    if not upcoming_events:
        return f"{summary}, no notable upcoming weather"

    upcoming_text = "; ".join(format_event(event) for event in upcoming_events)
    return f"{summary}, upcoming {upcoming_text}"


# =========================================================
# REPORTING / APPLICATION ENTRY POINT
# =========================================================

def build_report(session: Session) -> str:
    """Build the complete multi-location weather report."""
    report_lines = [
        f"Weather Monitor - {datetime.now().strftime('%m/%d/%Y')}",
        "",
    ]

    for site_name, (latitude, longitude) in SITES.items():
        try:
            report_lines.append(
                summarize_site(
                    session,
                    site_name,
                    latitude,
                    longitude,
                )
            )
        except RequestException as error:
            report_lines.append(
                f"{site_name}: ⚠️ Unable to retrieve forecast "
                f"({error.__class__.__name__})"
            )
        except (KeyError, TypeError, ValueError) as error:
            report_lines.append(
                f"{site_name}: ⚠️ Unexpected forecast data "
                f"({error.__class__.__name__})"
            )

    return "\n".join(report_lines)


def main() -> int:
    """Run the weather monitor and print the report."""
    with create_session() as session:
        print(build_report(session))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
