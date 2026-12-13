"""Heatmap grid: for each corridor point, risk and weather for hours 0..48 from departure.

The whole grid is computed server-side in one pass so the forecast slider never
has to call the API again.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from ..domain import risk
from ..domain.weather_select import weather_at
from ..providers import weather

HOURS = 49  # hours 0..48 inclusive


def build_heatmap(points: list, start_time: datetime, load_lbs: int, now: Optional[datetime] = None) -> dict:
    """`points` is [[lon, lat], ...]; `start_time` is the departure time (any timezone)."""
    now = now or datetime.now(timezone.utc)
    start = start_time.astimezone(timezone.utc)
    keys = [weather.snap_point(lat, lon) for lon, lat in points]
    days = weather.forecast_days_for(start + timedelta(hours=HOURS - 1), now)
    series_by_point = weather.fetch_series(keys, days)

    risk_rows, wind_rows, rain_rows, snow_rows = [], [], [], []
    available_hours = [False] * HOURS
    for key in keys:
        series = series_by_point[key]
        risk_row, wind_row, rain_row, snow_row = [], [], [], []
        for h in range(HOURS):
            sample = weather_at(series, start + timedelta(hours=h))
            if sample is None:
                # Beyond the forecast: report unavailable, never Low.
                risk_row.append(None)
                wind_row.append(None)
                rain_row.append(None)
                snow_row.append(None)
                continue
            available_hours[h] = True
            risk_row.append(risk.assess(sample.wind_mph, sample.rain_in_hr, sample.snow_in_hr, load_lbs).level)
            wind_row.append(sample.wind_mph)
            rain_row.append(sample.rain_in_hr)
            snow_row.append(sample.snow_in_hr)
        risk_rows.append(risk_row)
        wind_rows.append(wind_row)
        rain_rows.append(rain_row)
        snow_rows.append(snow_row)

    return {
        "hours": HOURS,
        "start_time": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "points": points,
        "risk": risk_rows,
        "wind": wind_rows,
        "rain": rain_rows,
        "snow": snow_rows,
        "available_hours": available_hours,
    }
