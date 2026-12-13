"""Pick the forecast hour that applies to a given arrival time.

Open-Meteo conventions (documented, to be confirmed in the verification step):
- wind_speed_10m is an instantaneous value at the timestamp -> use the nearest hour.
- rain, showers and snowfall are totals of the PRECEDING hour -> an ETA of 14:20
  falls in the hour ending 15:00, so use the 15:00 value (ceiling).
"""

import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class HourlySeries:
    """Hourly values for one location. Lists are aligned with `times` (UTC, hourly)."""

    times: list
    wind: list  # mph, sustained 10 m wind
    gust: list  # mph
    rain: list  # inch per hour (rain + showers)
    snow: list  # inch per hour (snowfall)
    _start: Optional[datetime] = field(default=None, repr=False)

    def __post_init__(self):
        self._start = self.times[0] if self.times else None


@dataclass(frozen=True)
class WeatherSample:
    wind_mph: float
    gust_mph: float
    rain_in_hr: float
    snow_in_hr: float


def _hours_since_start(series: HourlySeries, when: datetime) -> Optional[float]:
    if series._start is None:
        return None
    return (when - series._start).total_seconds() / 3600.0


def nearest_index(series: HourlySeries, when: datetime) -> Optional[int]:
    h = _hours_since_start(series, when)
    if h is None:
        return None
    idx = math.floor(h + 0.5)
    return idx if 0 <= idx < len(series.times) else None


def covering_index(series: HourlySeries, when: datetime) -> Optional[int]:
    """Index of the hour whose preceding-hour total contains `when`."""
    h = _hours_since_start(series, when)
    if h is None:
        return None
    idx = math.ceil(h - 1e-9)
    return idx if 0 <= idx < len(series.times) else None


def weather_at(series: HourlySeries, when: datetime) -> Optional[WeatherSample]:
    """Weather the truck meets at `when`, or None when outside the forecast or missing."""
    wi = nearest_index(series, when)
    pi = covering_index(series, when)
    if wi is None or pi is None:
        return None
    values = (series.wind[wi], series.gust[pi], series.rain[pi], series.snow[pi])
    if any(v is None for v in values):
        return None
    wind, gust, rain, snow = values
    # Rounded to display precision before classification, so the number shown
    # to the user always agrees with the level beside it.
    return WeatherSample(
        wind_mph=round(wind, 1),
        gust_mph=round(gust, 1),
        rain_in_hr=round(rain, 3),
        snow_in_hr=round(snow, 3),
    )
