"""TomTom Routing API client (truck mode).

ASSUMPTIONS TO CONFIRM against a real response (spike deferred until a key exists).
All of them live in `parse_routes`, so a different payload only changes that function:
  - `routes[].summary.lengthInMeters` and `.travelTimeInSeconds`
  - `routes[].legs[].points[]` with `latitude` / `longitude`
  - `routes[].guidance.instructions[]` with cumulative `routeOffsetInMeters`
    and `travelTimeInSeconds`, returned when `instructionsType=coded`
  - `maxAlternatives` works together with `travelMode=truck` and `vehicleWeight`
  - `vehicleWeight` is in kilograms
"""
import logging
from dataclasses import dataclass
from typing import Optional

import requests
from django.conf import settings

from ..errors import ProviderError

log = logging.getLogger(__name__)

BASE_URL = "https://api.tomtom.com/routing/1/calculateRoute"


@dataclass
class RawRoute:
    geometry: list  # [[lon, lat], ...]
    distance_m: float
    duration_s: float
    progress: Optional[list] = None  # [(distance_m, seconds), ...] or None
    synthesized: bool = False


def _require_key() -> str:
    key = settings.TOMTOM_API_KEY
    if not key:
        raise ProviderError("Routing is not configured: TOMTOM_API_KEY is missing.", 503, "routing_not_configured")
    return key


def calculate_routes(
    origin: tuple,
    destination: tuple,
    weight_kg: float,
    via: Optional[tuple] = None,
    max_alternatives: int = 2,
) -> list:
    """Routes from origin to destination, optionally through one waypoint. Points are (lat, lon)."""
    key = _require_key()
    waypoints = [origin] + ([via] if via else []) + [destination]
    path = ":".join(f"{lat:.6f},{lon:.6f}" for lat, lon in waypoints)
    params = {
        "key": key,
        "travelMode": "truck",
        "vehicleCommercial": "true",
        "vehicleWeight": int(round(weight_kg)),
        "routeType": "fastest",
        "traffic": "false",
        "routeRepresentation": "polyline",
        "instructionsType": "coded",
    }
    if via is None and max_alternatives > 0:
        params["maxAlternatives"] = max_alternatives  # alternatives are only requested without a via point
    try:
        response = requests.get(f"{BASE_URL}/{path}/json", params=params, timeout=45)
    except requests.RequestException as exc:
        log.warning("TomTom routing request failed: %s", exc)
        raise ProviderError("The routing service could not be reached.", 502, "routing_unreachable") from exc

    if response.status_code in (400, 404):
        # TomTom answers 400 when no route exists between the points or the input is unusable.
        raise ProviderError("No truck route was found between those places.", 422, "no_route")
    if response.status_code in (401, 403):
        raise ProviderError("The routing service rejected the API key.", 503, "routing_key_rejected")
    if response.status_code == 429:
        raise ProviderError("The routing service is rate limited. Please try again shortly.", 429, "routing_rate_limited")
    if response.status_code != 200:
        log.warning("TomTom returned %s: %s", response.status_code, response.text[:200])
        raise ProviderError("The routing service returned an error.", 502, "routing_error")
    return parse_routes(response.json())


def parse_routes(payload: dict) -> list:
    routes = []
    for item in payload.get("routes", []):
        geometry = [
            [p["longitude"], p["latitude"]]
            for leg in item.get("legs", [])
            for p in leg.get("points", [])
        ]
        if len(geometry) < 2:
            continue
        summary = item["summary"]
        progress = None
        instructions = item.get("guidance", {}).get("instructions", [])
        if instructions:
            table = [(0.0, 0.0)]
            for ins in instructions:
                offset = ins.get("routeOffsetInMeters")
                seconds = ins.get("travelTimeInSeconds")
                if offset is None or seconds is None:
                    table = None
                    break
                if offset >= table[-1][0]:
                    table.append((float(offset), float(seconds)))
            if table and len(table) > 2:
                end = (float(summary["lengthInMeters"]), float(summary["travelTimeInSeconds"]))
                if end[0] >= table[-1][0]:  # keep distances sorted for interpolation
                    table.append(end)
                    progress = table
        routes.append(
            RawRoute(
                geometry=geometry,
                distance_m=float(summary["lengthInMeters"]),
                duration_s=float(summary["travelTimeInSeconds"]),
                progress=progress,
            )
        )
    return routes
