from django.conf import settings
from django.http import FileResponse, HttpResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response

from ..errors import PlanError, ProviderError
from ..providers import geocoding
from ..services.heatmap import build_heatmap
from ..services.plan import build_plan
from .schema import geocode_schema, health_schema, heatmap_schema, plan_schema
from .serializers import HeatmapRequestSerializer, PlanRequestSerializer


def _error(exc) -> Response:
    return Response({"error": exc.message, "code": exc.code}, status=exc.status)


@health_schema
@api_view(["GET"])
def health(request):
    return Response({"status": "ok"})


@geocode_schema
@api_view(["GET"])
def geocode(request):
    query = request.query_params.get("q", "").strip()
    if len(query) < 3:
        return Response({"results": []})
    try:
        return Response({"results": geocoding.autocomplete(query)})
    except ProviderError as exc:
        return _error(exc)


@plan_schema
@api_view(["POST"])
def plan(request):
    serializer = PlanRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    try:
        result = build_plan(
            origin=data["origin"],
            destination=data["destination"],
            departure=data["departure_time"],
            load_lbs=data["load_lbs"],
            interval_miles=data["interval_miles"],
        )
    except (ProviderError, PlanError) as exc:
        return _error(exc)
    return Response(result)


@heatmap_schema
@api_view(["POST"])
def heatmap(request):
    serializer = HeatmapRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    try:
        result = build_heatmap(
            points=data["corridor"]["points"],
            start_time=data["corridor"]["start_time"],
            load_lbs=data["load_lbs"],
        )
    except ProviderError as exc:
        return _error(exc)
    return Response(result)


def spa_index(request):
    """Serve the built React app's index.html for any non-API path."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.exists():
        return HttpResponse(
            "The frontend is not built. Run `npm run build` in frontend/ or start the Vite dev server.",
            status=404,
            content_type="text/plain",
        )
    return FileResponse(index.open("rb"), content_type="text/html")
