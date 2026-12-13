"""Place search: TomTom Search (autocomplete and geocoding), Nominatim as a geocoding fallback.

Nominatim's usage policy forbids autocomplete, so it is used only to resolve a
submitted place name, at most one request per second, with a generic User-Agent.
"""
import logging
import threading
import time
from urllib.parse import quote

import requests
from django.conf import settings

from ..errors import ProviderError

log = logging.getLogger(__name__)

TOMTOM_SEARCH_URL = "https://api.tomtom.com/search/2/search/{query}.json"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "weather-truck-routing-assessment/1.0"
CACHE_TTL_S = 3600
CACHE_MAX = 500

_cache: dict = {}
_cache_lock = threading.Lock()
_nominatim_lock = threading.Lock()
_nominatim_last = 0.0


def _cache_get(key):
    with _cache_lock:
        entry = _cache.get(key)
        if entry and entry[0] > time.time():
            return entry[1]
    return None


def _cache_put(key, value):
    with _cache_lock:
        if len(_cache) >= CACHE_MAX:
            _cache.clear()
        _cache[key] = (time.time() + CACHE_TTL_S, value)


def _tomtom_search(query: str, limit: int, typeahead: bool) -> list:
    key = settings.TOMTOM_API_KEY
    if not key:
        raise ProviderError("Place search is not configured: TOMTOM_API_KEY is missing.", 503, "search_not_configured")
    params = {
        "key": key,
        "limit": limit,
        "typeahead": "true" if typeahead else "false",
        "countrySet": settings.GEOCODE_COUNTRY_SET,
        "language": "en-US",
    }
    try:
        response = requests.get(TOMTOM_SEARCH_URL.format(query=quote(query, safe="")), params=params, timeout=15)
    except requests.RequestException as exc:
        raise ProviderError("The place search service could not be reached.", 502, "search_unreachable") from exc
    if response.status_code == 429:
        raise ProviderError("Place search is rate limited. Please try again shortly.", 429, "search_rate_limited")
    if response.status_code in (401, 403):
        raise ProviderError("The place search service rejected the API key.", 503, "search_key_rejected")
    if response.status_code != 200:
        raise ProviderError("The place search service returned an error.", 502, "search_error")
    places = []
    for item in response.json().get("results", []):
        pos = item.get("position")
        if not pos:
            continue
        address = item.get("address", {})
        name = address.get("freeformAddress") or item.get("poi", {}).get("name")
        if name:
            places.append({"name": name, "lat": pos["lat"], "lon": pos["lon"]})
    return places


def autocomplete(query: str) -> list:
    """Up to 5 suggestions for the typed text. Cached; the browser debounces calls."""
    cache_key = ("ac", query.strip().lower())
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached
    places = _tomtom_search(query.strip(), limit=5, typeahead=True)
    _cache_put(cache_key, places)
    return places


def _nominatim_geocode(text: str) -> list:
    global _nominatim_last
    with _nominatim_lock:  # serialise, and keep to one request per second
        wait = 1.0 - (time.time() - _nominatim_last)
        if wait > 0:
            time.sleep(wait)
        _nominatim_last = time.time()
        try:
            response = requests.get(
                NOMINATIM_URL,
                params={"q": text, "format": "json", "limit": 1, "countrycodes": settings.GEOCODE_COUNTRY_SET.lower()},
                headers={"User-Agent": USER_AGENT},
                timeout=15,
            )
        except requests.RequestException:
            return []
    if response.status_code != 200:
        return []
    return [
        {"name": r.get("display_name", text), "lat": float(r["lat"]), "lon": float(r["lon"])}
        for r in response.json()
    ]


def geocode(text: str) -> dict:
    """Resolve typed text to one place. Raises ProviderError when nothing matches."""
    cache_key = ("geo", text.strip().lower())
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached
    places = []
    try:
        places = _tomtom_search(text.strip(), limit=1, typeahead=False)
    except ProviderError as exc:
        log.warning("TomTom geocoding failed (%s); trying Nominatim", exc.code)
    if not places:
        places = _nominatim_geocode(text.strip())
    if not places:
        raise ProviderError(f"Could not find a place called '{text}'.", 422, "place_not_found")
    _cache_put(cache_key, places[0])
    return places[0]
