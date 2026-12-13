from datetime import datetime, timedelta, timezone

from django.conf import settings
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

MAX_LOAD_LBS = 80_000
MAX_CORRIDOR_POINTS = 250


@extend_schema_field(OpenApiTypes.ANY)
class PlaceField(serializers.Field):
    """Free text, or {name, lat, lon} as picked from autocomplete."""

    def to_internal_value(self, data):
        if isinstance(data, str):
            text = data.strip()
            if not text:
                raise serializers.ValidationError("Enter a place.")
            if len(text) > 200:
                raise serializers.ValidationError("That place name is too long.")
            return text
        if isinstance(data, dict):
            try:
                lat, lon = float(data["lat"]), float(data["lon"])
            except (KeyError, TypeError, ValueError):
                raise serializers.ValidationError("A place needs numeric lat and lon.") from None
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise serializers.ValidationError("Latitude or longitude is out of range.")
            return {"name": str(data.get("name", ""))[:200], "lat": lat, "lon": lon}
        raise serializers.ValidationError("A place must be text or an object with lat and lon.")

    def to_representation(self, value):
        return value


class PlanRequestSerializer(serializers.Serializer):
    origin = PlaceField(help_text="Place name, or {name, lat, lon} from /api/geocode.")
    destination = PlaceField(help_text="Place name, or {name, lat, lon} from /api/geocode.")
    departure_time = serializers.DateTimeField(
        help_text="ISO 8601 with a UTC offset. From 1 hour ago to 11 days ahead."
    )
    load_lbs = serializers.IntegerField(
        min_value=1, max_value=MAX_LOAD_LBS, help_text="Cargo weight in pounds (not including the truck)."
    )
    interval_miles = serializers.ChoiceField(
        choices=[10, 25, 50], default=25, help_text="Distance between weather checkpoints."
    )

    def validate_departure_time(self, value: datetime):
        if value.tzinfo is None:
            raise serializers.ValidationError("Include a UTC offset, e.g. 2026-12-11T08:00:00-06:00.")
        now = datetime.now(timezone.utc)
        earliest = now - timedelta(hours=settings.DEPARTURE_PAST_HOURS)
        latest = now + timedelta(days=settings.DEPARTURE_FUTURE_DAYS)
        if value < earliest:
            raise serializers.ValidationError("Departure time is in the past.")
        if value > latest:
            raise serializers.ValidationError(
                f"Departure must be within {settings.DEPARTURE_FUTURE_DAYS} days; forecasts do not reach further."
            )
        return value


class HeatmapRequestSerializer(serializers.Serializer):
    corridor = serializers.DictField(
        help_text="The `corridor` object from /api/plan: `points` as [lon, lat] (at most 250) and `start_time`."
    )
    load_lbs = serializers.IntegerField(min_value=1, max_value=MAX_LOAD_LBS, help_text="Cargo weight in pounds.")

    def validate_corridor(self, value):
        points = value.get("points")
        if not isinstance(points, list) or not points:
            raise serializers.ValidationError("corridor.points must be a non-empty list.")
        if len(points) > MAX_CORRIDOR_POINTS:
            raise serializers.ValidationError(f"At most {MAX_CORRIDOR_POINTS} corridor points are allowed.")
        clean = []
        for p in points:
            try:
                lon, lat = float(p[0]), float(p[1])
            except (TypeError, ValueError, IndexError, KeyError):
                raise serializers.ValidationError("Each point must be [lon, lat].") from None
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise serializers.ValidationError("A corridor point is out of range.")
            clean.append([lon, lat])
        start = serializers.DateTimeField().to_internal_value(value.get("start_time"))
        return {"points": clean, "start_time": start}
