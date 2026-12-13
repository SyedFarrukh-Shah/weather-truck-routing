"""Geometry helpers: distance along a polyline, checkpoints and ETA interpolation."""

import bisect
import math

EARTH_RADIUS_MILES = 3958.7613


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(min(1.0, math.sqrt(a)))


def initial_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlmb = math.radians(lon2 - lon1)
    y = math.sin(dlmb) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dlmb)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def cumulative_miles(geometry: list) -> list:
    """Cumulative great-circle miles along [[lon, lat], ...]; first entry is 0."""
    cum = [0.0]
    for (lon1, lat1), (lon2, lat2) in zip(geometry, geometry[1:]):
        cum.append(cum[-1] + haversine_miles(lat1, lon1, lat2, lon2))
    return cum


def checkpoint_miles(total_miles: float, interval_miles: float) -> list:
    """Miles 0, I, 2I, ... plus the destination. The last gap may be shorter."""
    if total_miles <= 0:
        return [0.0]
    miles = [0.0]
    k = 1
    while k * interval_miles < total_miles - 1e-6:
        miles.append(k * interval_miles)
        k += 1
    miles.append(total_miles)
    return miles


def checkpoint_segments(miles: list, total_miles: float) -> list:
    """Road length each checkpoint stands for.

    Boundaries sit halfway between neighbouring checkpoints, so every mile of
    the route belongs to exactly one checkpoint and the lengths sum to the total.
    """
    if len(miles) == 1:
        return [max(total_miles, 0.0)]
    bounds = [0.0] + [(a + b) / 2 for a, b in zip(miles, miles[1:])] + [total_miles]
    return [bounds[i + 1] - bounds[i] for i in range(len(miles))]


def point_at_fraction(geometry: list, cum: list, fraction: float) -> tuple:
    """(lat, lon, bearing) at a fraction (0..1) of the polyline length."""
    if len(geometry) == 1:
        lon, lat = geometry[0]
        return lat, lon, 0.0
    total = cum[-1]
    target = min(max(fraction, 0.0), 1.0) * total
    i = bisect.bisect_right(cum, target) - 1
    i = min(max(i, 0), len(geometry) - 2)
    seg = cum[i + 1] - cum[i]
    t = 0.0 if seg <= 0 else (target - cum[i]) / seg
    lon1, lat1 = geometry[i]
    lon2, lat2 = geometry[i + 1]
    lat = lat1 + (lat2 - lat1) * t
    lon = lon1 + (lon2 - lon1) * t
    return lat, lon, initial_bearing(lat1, lon1, lat2, lon2)


def interpolate_time(progress: list, distance_m: float) -> float:
    """Seconds elapsed at `distance_m`, from [(distance_m, seconds), ...] sorted by distance."""
    if distance_m <= progress[0][0]:
        return progress[0][1]
    if distance_m >= progress[-1][0]:
        return progress[-1][1]
    dists = [p[0] for p in progress]
    i = bisect.bisect_right(dists, distance_m) - 1
    d0, t0 = progress[i]
    d1, t1 = progress[i + 1]
    if d1 <= d0:
        return t0
    return t0 + (t1 - t0) * (distance_m - d0) / (d1 - d0)


def proportional_progress(distance_m: float, duration_s: float) -> list:
    """Fallback progress table: constant speed over the whole route."""
    return [(0.0, 0.0), (distance_m, duration_s)]


def simplify_geometry(geometry: list, max_points: int = 1500) -> list:
    """Thin a polyline for the browser by striding; keeps first and last point."""
    if len(geometry) <= max_points:
        return geometry
    step = math.ceil(len(geometry) / max_points)
    thinned = geometry[::step]
    if thinned[-1] != geometry[-1]:
        thinned.append(geometry[-1])
    return thinned
