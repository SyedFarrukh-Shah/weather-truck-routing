"""The planning pipeline: places -> routes -> checkpoints -> weather -> risk -> ranking."""

from datetime import datetime, timedelta, timezone
from typing import Optional

from django.conf import settings

from ..domain import ranking, risk
from ..domain.corridor import MAX_CELLS, build_corridor
from ..domain.sampling import (
    checkpoint_miles,
    checkpoint_segments,
    cumulative_miles,
    interpolate_time,
    point_at_fraction,
    proportional_progress,
    simplify_geometry,
)
from ..domain.units import M_PER_MILE, lb_to_kg
from ..domain.weather_select import weather_at
from ..errors import PlanError
from ..providers import geocoding, weather
from .route_options import get_route_options

ROUTE_LABELS = ("Route A", "Route B", "Route C")
MIN_HEATMAP_CELLS = 100
HEATMAP_HOURS_AFTER_DEPARTURE = 48


def resolve_place(place) -> dict:
    """A place is either free text or {name, lat, lon} picked from autocomplete."""
    if isinstance(place, dict):
        return {
            "name": place.get("name") or f"{place['lat']:.4f}, {place['lon']:.4f}",
            "lat": place["lat"],
            "lon": place["lon"],
        }
    return geocoding.geocode(place)


def _build_checkpoints(raw, departure: datetime, interval_miles: float) -> list:
    total_miles = raw.distance_m / M_PER_MILE
    cum = cumulative_miles(raw.geometry)
    miles = checkpoint_miles(total_miles, interval_miles)
    segments = checkpoint_segments(miles, total_miles)
    progress = raw.progress or proportional_progress(raw.distance_m, raw.duration_s)
    checkpoints = []
    for mile, segment in zip(miles, segments):
        fraction = mile / total_miles if total_miles else 0.0
        lat, lon, _ = point_at_fraction(raw.geometry, cum, fraction)
        seconds = interpolate_time(progress, mile * M_PER_MILE)
        checkpoints.append(
            {
                "mile": round(mile, 1),
                "segment_miles": round(segment, 2),
                "lat": round(lat, 5),
                "lon": round(lon, 5),
                "eta": (departure + timedelta(seconds=seconds)),
            }
        )
    return checkpoints


def _assess_checkpoint(cp: dict, series_by_point: dict, load_lbs: float) -> None:
    """Fill in weather, levels and level for one checkpoint (in place)."""
    series = series_by_point[weather.snap_point(cp["lat"], cp["lon"])]
    sample = weather_at(series, cp["eta"])
    if sample is None:
        cp.update(weather=None, levels=None, load_adjusted=False, level=None, forecast_available=False)
        return
    a = risk.assess(sample.wind_mph, sample.rain_in_hr, sample.snow_in_hr, load_lbs)
    cp.update(
        weather={
            "wind_mph": sample.wind_mph,
            "gust_mph": sample.gust_mph,
            "rain_in_hr": sample.rain_in_hr,
            "snow_in_hr": sample.snow_in_hr,
        },
        levels=a.levels_by_name(),
        load_adjusted=a.load_adjusted,
        level=risk.LEVEL_NAMES[a.level],
        forecast_available=True,
    )


def build_plan(
    origin,
    destination,
    departure: datetime,
    load_lbs: int,
    interval_miles: int,
    now: Optional[datetime] = None,
) -> dict:
    now = now or datetime.now(timezone.utc)
    o = resolve_place(origin)
    d = resolve_place(destination)
    if (o["lat"], o["lon"]) == (d["lat"], d["lon"]):
        raise PlanError("Origin and destination are the same place.", 422, "same_place")

    gross_lbs = load_lbs + settings.TRUCK_TARE_LBS  # routing needs the whole vehicle
    raw_routes = get_route_options((o["lat"], o["lon"]), (d["lat"], d["lon"]), lb_to_kg(gross_lbs))

    routes = []
    for index, raw in enumerate(raw_routes):
        checkpoints = _build_checkpoints(raw, departure, interval_miles)
        routes.append({"raw": raw, "checkpoints": checkpoints, "index": index})

    # One weather request for every checkpoint of every route (snapped and deduplicated).
    all_points = [weather.snap_point(cp["lat"], cp["lon"]) for r in routes for cp in r["checkpoints"]]
    # The heatmap request that follows shares this budget, and reuses cached
    # locations when both ask for the same number of days.
    checkpoint_locations = len(set(all_points))
    cells_left = settings.WEATHER_LOCATION_BUDGET - checkpoint_locations
    if cells_left < MIN_HEATMAP_CELLS:
        advice = "Choose a wider spacing (25 or 50 miles)." if interval_miles < 50 else "Try a shorter trip."
        raise PlanError(f"This trip needs too many weather lookups. {advice}", 422, "trip_too_large")
    corridor_points, cell_deg = build_corridor(
        [r["raw"].geometry for r in routes], max_cells=min(cells_left, MAX_CELLS)
    )

    latest = max(cp["eta"] for r in routes for cp in r["checkpoints"])
    latest = max(latest, departure + timedelta(hours=HEATMAP_HOURS_AFTER_DEPARTURE))
    days = weather.forecast_days_for(latest, now)
    series_by_point = weather.fetch_series(all_points, days)

    out_routes = []
    for r in routes:
        raw = r["raw"]
        for cp in r["checkpoints"]:
            _assess_checkpoint(cp, series_by_point, load_lbs)
        arrival = departure + timedelta(seconds=raw.duration_s)
        for cp in r["checkpoints"]:
            cp["eta"] = cp["eta"].astimezone(departure.tzinfo).isoformat()
        out_routes.append(
            {
                "id": f"r{r['index'] + 1}",
                "label": ROUTE_LABELS[r["index"]],
                "synthesized": raw.synthesized,
                "geometry": [[round(x, 5), round(y, 5)] for x, y in simplify_geometry(raw.geometry)],
                "distance_miles": round(raw.distance_m / M_PER_MILE, 1),
                "duration_s": int(raw.duration_s),
                "arrival_time": arrival.astimezone(departure.tzinfo).isoformat(),
                "summary": ranking.summarize(r["checkpoints"]),
                "checkpoints": r["checkpoints"],
            }
        )

    recommended_id = ranking.apply_ranking(out_routes)
    best = next(r for r in out_routes if r["id"] == recommended_id)

    return {
        "origin": o,
        "destination": d,
        "recommended_route_id": recommended_id,
        "travel_advised": not best["summary"]["not_recommended"],
        "routing_weight_lbs": gross_lbs,
        "routes": out_routes,
        "corridor": {
            "points": corridor_points,
            "cell_deg": cell_deg,
            "start_time": departure.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    }
