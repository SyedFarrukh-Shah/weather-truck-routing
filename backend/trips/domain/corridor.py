"""The trip corridor as a grid of square cells, used by the heatmap."""

import math

from .sampling import EARTH_RADIUS_MILES, cumulative_miles, point_at_fraction

MAX_CELLS = 250
START_CELL_DEG = 0.25
NEIGHBOURS = 1  # cells kept on each side of the cell the road passes through
MILES_PER_DEG_LAT = 69.0


def destination_point(lat: float, lon: float, bearing_deg: float, miles: float) -> tuple:
    d = miles / EARTH_RADIUS_MILES
    br = math.radians(bearing_deg)
    p1, l1 = math.radians(lat), math.radians(lon)
    p2 = math.asin(math.sin(p1) * math.cos(d) + math.cos(p1) * math.sin(d) * math.cos(br))
    l2 = l1 + math.atan2(math.sin(br) * math.sin(d) * math.cos(p1), math.cos(d) - math.sin(p1) * math.sin(p2))
    return math.degrees(p2), (math.degrees(l2) + 540) % 360 - 180


def _cells(geometries: list, cell: float) -> dict:
    """Ordered set of (row, column) indexes covering every route and its surroundings."""
    cells: dict = {}
    step_miles = cell * MILES_PER_DEG_LAT / 3  # small enough not to skip a cell
    span = range(-NEIGHBOURS, NEIGHBOURS + 1)
    for geometry in geometries:
        cum = cumulative_miles(geometry)
        n = max(1, math.ceil(cum[-1] / step_miles))
        for i in range(n + 1):
            lat, lon, _ = point_at_fraction(geometry, cum, i / n)
            row, col = round(lat / cell), round(lon / cell)
            for dr in span:
                for dc in span:
                    cells.setdefault((row + dr, col + dc), None)
    return cells


def build_corridor(geometries: list, max_cells: int = MAX_CELLS) -> tuple:
    """([[lon, lat] cell centres], cell size in degrees).

    Cells grow until there are at most `max_cells`, which bounds both the weather
    requests and the size of the heatmap response.
    """
    cell = START_CELL_DEG
    cells = _cells(geometries, cell)
    for _ in range(20):
        if len(cells) <= max_cells:
            break
        cell = round(cell * 1.25, 4)
        cells = _cells(geometries, cell)
    return [[round(col * cell, 4), round(row * cell, 4)] for row, col in cells], cell
