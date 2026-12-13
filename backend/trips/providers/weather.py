"""Open-Meteo client (free, no API key).

Locations are snapped to a 0.1 degree grid (about 7 miles) before fetching. That
is finer than the forecast model's own resolution, it lets nearby checkpoints
share a request, and it keeps us well inside Open-Meteo's per-minute limit
(each location in a request counts toward it).
"""

import logging
import threading
import time
from datetime import datetime, timezone

import requests
from django.conf import settings

from ..domain.units import to_inch, to_mph
from ..domain.weather_select import HourlySeries
from ..errors import ProviderError

log = logging.getLogger(__name__)

BASE_URL = "https://api.open-meteo.com/v1/forecast"
HOURLY_FIELDS = "wind_speed_10m,wind_gusts_10m,rain,showers,snowfall"
CHUNK_SIZE = 200  # a few hundred coordinates fit in one GET; 800 hit HTTP 414
# Open-Meteo counts a request longer than two weeks as more than one call.
FORECAST_DAY_BUCKETS = (3, 7, 14)
MAX_FORECAST_DAYS = 14

_cache: dict = {}
_cache_lock = threading.Lock()


def snap_point(lat: float, lon: float) -> tuple:
    return round(lat, 1), round(lon, 1)


def forecast_days_for(latest: datetime, now: datetime) -> int:
    """Smallest bucket that covers `latest`. Open-Meteo's timeline starts at 00:00 GMT today."""
    days = (latest.astimezone(timezone.utc).date() - now.astimezone(timezone.utc).date()).days + 1
    days = min(max(days, 1), MAX_FORECAST_DAYS)
    return next(b for b in FORECAST_DAY_BUCKETS if b >= days)


def _cached(key: tuple, days: int, now: float):
    entry = _cache.get(key)
    if entry and entry[0] > now and entry[1] >= days:
        return entry[2]
    return None


def fetch_series(points: list, days: int) -> dict:
    """{(lat, lon): HourlySeries} for snapped points. Raises ProviderError on failure."""
    ttl = settings.WEATHER_CACHE_TTL_S
    now = time.time()
    result = {}
    missing = []
    with _cache_lock:
        for key in dict.fromkeys(points):
            hit = _cached(key, days, now)
            if hit is not None:
                result[key] = hit
            else:
                missing.append(key)

    for start in range(0, len(missing), CHUNK_SIZE):
        chunk = missing[start : start + CHUNK_SIZE]
        series_list = _request_chunk(chunk, days)
        with _cache_lock:
            for key, series in zip(chunk, series_list):
                _cache[key] = (time.time() + ttl, days, series)
                result[key] = series
    return result


def _request_chunk(chunk: list, days: int) -> list:
    params = {
        "latitude": ",".join(f"{lat:.1f}" for lat, _ in chunk),
        "longitude": ",".join(f"{lon:.1f}" for _, lon in chunk),
        "hourly": HOURLY_FIELDS,
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "GMT",
        "forecast_days": days,
    }
    response = None
    for attempt in range(2):
        try:
            response = requests.get(BASE_URL, params=params, timeout=30)
        except requests.RequestException as exc:
            log.warning("Open-Meteo request failed: %s", exc)
            raise ProviderError("The weather service could not be reached.", 502, "weather_unreachable") from exc
        if response.status_code != 429:
            break
        if attempt == 0:
            time.sleep(2.5)
    if response.status_code == 429:
        raise ProviderError(
            "The weather service is rate limited right now. Please try again in a minute.",
            429,
            "weather_rate_limited",
        )
    if response.status_code != 200:
        log.warning("Open-Meteo returned %s: %s", response.status_code, response.text[:200])
        raise ProviderError("The weather service returned an error.", 502, "weather_error")

    payload = response.json()
    if isinstance(payload, dict):  # a single location comes back as an object, not a list
        payload = [payload]
    if len(payload) != len(chunk):
        raise ProviderError("The weather service returned an unexpected response.", 502, "weather_error")
    return [_parse_location(item) for item in payload]


def _parse_location(item: dict) -> HourlySeries:
    hourly = item["hourly"]
    units = item["hourly_units"]
    times = [datetime.fromisoformat(t).replace(tzinfo=timezone.utc) for t in hourly["time"]]

    def convert(name, fn):
        return [None if v is None else fn(v, units[name]) for v in hourly[name]]

    wind = convert("wind_speed_10m", to_mph)
    gust = convert("wind_gusts_10m", to_mph)
    rain_liquid = convert("rain", to_inch)
    showers = convert("showers", to_inch)
    snow = convert("snowfall", to_inch)
    # Liquid rain only: total `precipitation` would count snow as rain.
    rain = [None if r is None or s is None else r + s for r, s in zip(rain_liquid, showers)]
    return HourlySeries(times=times, wind=wind, gust=gust, rain=rain, snow=snow)
