"""How much two routes share the same road."""

import math

from .sampling import cumulative_miles, point_at_fraction

SAMPLE_MILES = 0.5
CELL_DEG = 0.02  # about 1.4 miles
DUPLICATE_SHARE = 0.9


def _cells(geometry: list) -> list:
    cum = cumulative_miles(geometry)
    n = max(1, math.ceil(cum[-1] / SAMPLE_MILES))
    cells = []
    for i in range(n + 1):
        lat, lon, _ = point_at_fraction(geometry, cum, i / n)
        cells.append((round(lat / CELL_DEG), round(lon / CELL_DEG)))
    return cells


def shared_fraction(a: list, b: list) -> float:
    """Fraction of route `a` that runs within about a cell of route `b`."""
    near_b = {(r + dr, c + dc) for r, c in set(_cells(b)) for dr in (-1, 0, 1) for dc in (-1, 0, 1)}
    cells_a = _cells(a)
    return sum(cell in near_b for cell in cells_a) / len(cells_a)


def is_same_route(a: list, b: list) -> bool:
    """True only when each route lies almost entirely on the other."""
    return shared_fraction(a, b) > DUPLICATE_SHARE and shared_fraction(b, a) > DUPLICATE_SHARE
