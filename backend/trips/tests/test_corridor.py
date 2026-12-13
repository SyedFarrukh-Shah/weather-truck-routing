import pytest

from trips.domain import corridor
from trips.domain.sampling import haversine_miles


def line(n=60, lon0=-100.0, lat=40.0, step=0.1):
    return [[lon0 + i * step, lat] for i in range(n)]


def test_cells_are_unique_and_capped():
    cells, size = corridor.build_corridor([line(), line(lat=40.05)], max_cells=60)
    assert 0 < len(cells) <= 60
    assert size >= corridor.START_CELL_DEG
    assert len({tuple(c) for c in cells}) == len(cells)


def test_corridor_covers_both_sides_of_the_route():
    cells, _ = corridor.build_corridor([line()])
    lats = [c[1] for c in cells]
    assert min(lats) < 40.0 < max(lats)


def test_cells_leave_no_gap_along_the_route():
    geometry = line()
    cells, size = corridor.build_corridor([geometry])
    for lon, lat in geometry:
        assert any(abs(lon - x) <= size / 2 + 1e-6 and abs(lat - y) <= size / 2 + 1e-6 for x, y in cells)


def test_destination_point_moves_the_requested_distance():
    lat, lon = corridor.destination_point(40.0, -100.0, 90, 15)
    assert haversine_miles(40.0, -100.0, lat, lon) == pytest.approx(15, abs=0.05)
