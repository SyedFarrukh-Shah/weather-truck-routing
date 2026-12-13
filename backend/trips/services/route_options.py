"""Get up to three distinct route options: real alternatives first, constructed ones if needed.

Alternatives that run almost entirely on the same road are dropped. If fewer than
three remain, extra routes are built through a waypoint offset sideways from the
middle of the main route. Those are flagged `synthesized` and labelled in the UI.
"""

import logging

from ..domain.corridor import destination_point
from ..domain.overlap import is_same_route
from ..domain.sampling import cumulative_miles, point_at_fraction
from ..domain.units import meters_to_miles
from ..errors import PlanError, ProviderError
from ..providers import routing

log = logging.getLogger(__name__)

WANTED_ROUTES = 3
MIN_OFFSET_MILES = 15.0
MAX_DETOUR_FACTOR = 1.6  # constructed routes may take at most this much longer than the fastest
# (side of the main route, offset as a fraction of its length)
VIA_ATTEMPTS = ((90, 0.08), (-90, 0.08), (90, 0.16), (-90, 0.16))


def _is_new(candidate, kept: list) -> bool:
    return not any(is_same_route(candidate.geometry, other.geometry) for other in kept)


def get_route_options(origin: tuple, destination: tuple, weight_kg: float) -> list:
    """One to three distinct RawRoute objects (lat/lon tuples in, routes out)."""
    found = routing.calculate_routes(origin, destination, weight_kg, max_alternatives=2)
    if not found:
        raise PlanError("No truck route was found between those places.", 422, "no_route")

    routes = []
    for candidate in found:
        if len(routes) < WANTED_ROUTES and _is_new(candidate, routes):
            routes.append(candidate)

    if len(routes) < WANTED_ROUTES:
        main = routes[0]
        cum = cumulative_miles(main.geometry)
        lat, lon, bearing = point_at_fraction(main.geometry, cum, 0.5)
        longest_allowed = MAX_DETOUR_FACTOR * min(r.duration_s for r in routes)
        for side, fraction in VIA_ATTEMPTS:
            if len(routes) >= WANTED_ROUTES:
                break
            offset = max(MIN_OFFSET_MILES, fraction * meters_to_miles(main.distance_m))
            via = destination_point(lat, lon, (bearing + side) % 360, offset)
            try:
                candidates = routing.calculate_routes(origin, destination, weight_kg, via=via, max_alternatives=0)
            except (ProviderError, PlanError) as exc:
                log.info("Could not construct a route (%s)", exc.code)
                continue
            for candidate in candidates[:1]:
                if candidate.duration_s <= longest_allowed and _is_new(candidate, routes):
                    candidate.synthesized = True
                    routes.append(candidate)
    return routes
