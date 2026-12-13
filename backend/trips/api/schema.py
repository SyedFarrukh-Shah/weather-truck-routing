"""OpenAPI descriptions for Swagger UI. Documentation only: validation lives in serializers.py."""

from datetime import UTC, datetime, timedelta

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, OpenApiResponse, extend_schema

from .serializers import HeatmapRequestSerializer, PlanRequestSerializer

# Built at start-up so "Try it out" sends a departure that is still in the future.
_TOMORROW = (datetime.now(UTC) + timedelta(days=1)).replace(minute=0, second=0, microsecond=0)


def _ok(description: str) -> OpenApiResponse:
    return OpenApiResponse(response=OpenApiTypes.OBJECT, description=description)


def _request(name: str, value: dict) -> OpenApiExample:
    return OpenApiExample(name, value=value, request_only=True)


def _response(name: str, value: dict, status: int = 200) -> OpenApiExample:
    return OpenApiExample(name, value=value, response_only=True, status_codes=[str(status)])


# --- health -----------------------------------------------------------------

health_schema = extend_schema(
    tags=["System"],
    summary="Status check",
    description="Confirms the API is running. It does not call any third-party service.",
    responses={200: _ok("The API is up.")},
    examples=[_response("Running", {"status": "ok"})],
)

# --- geocode ----------------------------------------------------------------

geocode_schema = extend_schema(
    tags=["Places"],
    summary="Place suggestions",
    description=(
        "Autocomplete for the origin and destination fields, using TomTom Search (US and Canada by default). "
        "Returns up to 5 places. Queries shorter than 3 characters return an empty list without calling TomTom. "
        "Results are cached for 1 hour, and the API key stays on the server."
    ),
    parameters=[OpenApiParameter("q", str, required=True, description="Text typed by the user, e.g. `salt lake`.")],
    responses={
        200: _ok("`results` is a list of `{name, lat, lon}`."),
        429: _ok("`search_rate_limited`, or too many requests from this client."),
        502: _ok("`search_unreachable` or `search_error`."),
        503: _ok("`search_not_configured` or `search_key_rejected`: check `TOMTOM_API_KEY`."),
    },
    examples=[
        _response("Match", {"results": [{"name": "Salt Lake City, UT", "lat": 40.7608, "lon": -111.891}]}),
    ],
)

# --- plan -------------------------------------------------------------------

_PLAN_DESCRIPTION = """
Compares up to three truck routes by the weather the driver will meet, and recommends one.

**Steps**
1. Resolve the two places.
2. Get truck routes from TomTom. Routing uses cargo plus 35,000 lb for the empty truck and trailer.
3. Place a checkpoint every 10, 25 or 50 miles, plus the destination.
4. Estimate the arrival time at each checkpoint and read the Open-Meteo forecast for that hour.
5. Classify each checkpoint and rank the routes.

**Risk levels** (the worst of wind, rain and snow)

| | low | moderate | high | severe | no_travel |
|---|---|---|---|---|---|
| Wind (mph) | < 25 | 25-34 | 35-44 | 45-54 | >= 55 |
| Rain (in/hr) | < 0.10 | 0.10-0.25 | 0.25-0.50 | 0.50-1.00 | > 1.00 |
| Snow (in/hr) | < 0.5 | 0.5-1.0 | 1.0-2.0 | 2.0-3.0 | > 3.0 |

A value on a shared boundary goes to the higher level. Load rules use cargo weight and apply to wind:
45-54 mph with more than 30,000 lb is `no_travel`; 35-44 mph with more than 40,000 lb is `severe`.

**Ranking**, in order: fewest No Travel miles, fewest miles without a forecast, fewest Severe miles,
fewest High miles, lowest average risk, shortest travel time.

**Reading the response**
- `recommended_route_id`: the best route. `travel_advised` is false when even that route has No Travel miles.
- `routes[].summary`: miles at each level, average risk (0-4), rank and the reasons for it.
- `routes[].checkpoints[]`: mile, position, ETA, weather, level per variable and overall.
  `forecast_available: false` means the time is beyond the forecast; it is never counted as low.
- `routes[].synthesized`: the route was built through a waypoint because TomTom returned fewer than three.
- `corridor`: pass it unchanged to `POST /api/heatmap`.
"""

_PLAN_RESPONSE = {
    "origin": {"name": "Denver, CO", "lat": 39.7392, "lon": -104.9903},
    "destination": {"name": "Salt Lake City, UT", "lat": 40.7608, "lon": -111.891},
    "recommended_route_id": "r1",
    "travel_advised": True,
    "routing_weight_lbs": 77000,
    "routes": [
        {
            "id": "r1",
            "label": "Route A",
            "synthesized": False,
            "geometry": [[-104.9903, 39.7392], [-111.891, 40.7608]],
            "distance_miles": 525.6,
            "duration_s": 29280,
            "arrival_time": "2026-12-14T01:07:00+05:00",
            "summary": {
                "miles_by_level": {"low": 500.6, "moderate": 25.0, "high": 0.0, "severe": 0.0, "no_travel": 0.0},
                "avg_risk": 0.05,
                "unavailable_miles": 0.0,
                "rank": 1,
                "not_recommended": False,
                "reasons": ["Fewer High miles than Route B (0.0 vs 25.0)"],
            },
            "checkpoints": [
                {
                    "mile": 25.0,
                    "segment_miles": 25.0,
                    "lat": 40.08,
                    "lon": -104.98,
                    "eta": "2026-12-13T17:25:00+05:00",
                    "weather": {"wind_mph": 27.4, "gust_mph": 41.0, "rain_in_hr": 0.0, "snow_in_hr": 0.0},
                    "levels": {"wind": "moderate", "rain": "low", "snow": "low"},
                    "load_adjusted": False,
                    "level": "moderate",
                    "forecast_available": True,
                }
            ],
        }
    ],
    "corridor": {"points": [[-105.0, 40.0]], "cell_deg": 0.25, "start_time": "2026-12-13T12:00:00Z"},
}

plan_schema = extend_schema(
    tags=["Trips"],
    summary="Plan routes and recommend the safest",
    description=_PLAN_DESCRIPTION,
    request=PlanRequestSerializer,
    responses={
        200: _ok("Routes, checkpoints, recommendation and the corridor for the heatmap."),
        400: _ok("Invalid input. The body maps each field to its messages."),
        422: _ok("`place_not_found`, `same_place`, `no_route` or `trip_too_large`."),
        429: _ok("`routing_rate_limited`, `weather_rate_limited`, or too many requests from this client."),
        502: _ok("`routing_unreachable`, `routing_error`, `weather_unreachable` or `weather_error`."),
        503: _ok("`routing_not_configured` or `routing_key_rejected`: check `TOMTOM_API_KEY`."),
    },
    examples=[
        _request(
            "Denver to Salt Lake City",
            {
                "origin": {"name": "Denver, CO", "lat": 39.7392, "lon": -104.9903},
                "destination": {"name": "Salt Lake City, UT", "lat": 40.7608, "lon": -111.891},
                "departure_time": _TOMORROW.isoformat(),
                "load_lbs": 42000,
                "interval_miles": 25,
            },
        ),
        _request(
            "Typed place names",
            {
                "origin": "Chicago, IL",
                "destination": "Denver, CO",
                "departure_time": _TOMORROW.isoformat(),
                "load_lbs": 25000,
                "interval_miles": 50,
            },
        ),
        _response("Planned (shortened: one route, one checkpoint)", _PLAN_RESPONSE),
        _response("Invalid input", {"load_lbs": ["Ensure this value is less than or equal to 80000."]}, 400),
        _response(
            "Trip too large", {"error": "This trip needs too many weather lookups.", "code": "trip_too_large"}, 422
        ),
    ],
)

# --- heatmap ----------------------------------------------------------------

heatmap_schema = extend_schema(
    tags=["Trips"],
    summary="Corridor forecast for hours 0-48",
    description=(
        "Returns the forecast for every corridor cell for 49 hours from `start_time`, in one response, so the "
        "slider never calls the API again. Send the `corridor` object from `POST /api/plan` with the same cargo "
        "weight.\n\n"
        "`risk`, `wind`, `rain` and `snow` each hold one row per point and 49 values per row. `risk` is 0 (low) "
        "to 4 (no_travel) with the load rules applied; wind is in mph, rain and snow in in/hr. `null` means the "
        "hour is beyond the forecast."
    ),
    request=HeatmapRequestSerializer,
    responses={
        200: _ok("Forecast grid."),
        400: _ok("Invalid input: up to 250 points, each `[lon, lat]`."),
        429: _ok("`weather_rate_limited`, or too many requests from this client."),
        502: _ok("`weather_unreachable` or `weather_error`."),
    },
    examples=[
        _request(
            "Two corridor cells",
            {
                "corridor": {"points": [[-105.0, 40.0], [-104.75, 40.0]], "start_time": _TOMORROW.isoformat()},
                "load_lbs": 42000,
            },
        ),
        _response(
            "Forecast (shortened: 3 of 49 hours)",
            {
                "hours": 49,
                "start_time": "2026-12-13T12:00:00Z",
                "points": [[-105.0, 40.0]],
                "risk": [[0, 1, 1]],
                "wind": [[18.2, 26.0, 31.5]],
                "rain": [[0.0, 0.0, 0.0]],
                "snow": [[0.0, 0.0, 0.1]],
                "available_hours": [True, True, True],
            },
        ),
    ],
)
