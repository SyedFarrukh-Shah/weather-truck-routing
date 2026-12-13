"""OpenAPI descriptions for Swagger UI. Documentation only: validation lives in serializers.py."""
from datetime import UTC, datetime, timedelta

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema

from .serializers import HeatmapRequestSerializer, PlanRequestSerializer

# Built at start-up so "Try it out" sends a departure that is still in the future.
_TOMORROW = (datetime.now(UTC) + timedelta(days=1)).replace(minute=0, second=0, microsecond=0)

_PLAN_EXAMPLE = OpenApiExample(
    "Denver to Salt Lake City",
    value={
        "origin": {"name": "Denver, CO", "lat": 39.7392, "lon": -104.9903},
        "destination": {"name": "Salt Lake City, UT", "lat": 40.7608, "lon": -111.891},
        "departure_time": _TOMORROW.isoformat(),
        "load_lbs": 42000,
        "interval_miles": 25,
    },
    request_only=True,
)

_HEATMAP_EXAMPLE = OpenApiExample(
    "Two corridor cells",
    value={
        "corridor": {"points": [[-105.0, 40.0], [-104.75, 40.0]], "start_time": _TOMORROW.isoformat()},
        "load_lbs": 42000,
    },
    request_only=True,
)

health_schema = extend_schema(summary="Status check", responses=OpenApiTypes.OBJECT)

geocode_schema = extend_schema(
    summary="Place suggestions",
    parameters=[OpenApiParameter("q", str, required=True, description="At least 3 characters.")],
    responses=OpenApiTypes.OBJECT,
)

plan_schema = extend_schema(
    summary="Plan routes",
    description=(
        "Returns up to three truck routes with checkpoints, risk levels, ETAs and a recommendation. "
        "`origin` and `destination` take a place name or `{name, lat, lon}`."
    ),
    request=PlanRequestSerializer,
    responses=OpenApiTypes.OBJECT,
    examples=[_PLAN_EXAMPLE],
)

heatmap_schema = extend_schema(
    summary="Corridor forecast",
    description="Risk, wind, rain and snow for each corridor cell, hours 0-48 from `start_time`.",
    request=HeatmapRequestSerializer,
    responses=OpenApiTypes.OBJECT,
    examples=[_HEATMAP_EXAMPLE],
)
