import pytest

from trips.domain import sampling


def test_checkpoint_miles_with_short_last_piece():
    miles = sampling.checkpoint_miles(237, 25)
    assert miles[0] == 0
    assert miles[-1] == 237
    assert len(miles) == 11  # 0, 25, ..., 225, 237
    segments = sampling.checkpoint_segments(miles, 237)
    assert sum(segments) == pytest.approx(237)
    assert all(s > 0 for s in segments)


def test_checkpoint_miles_exact_multiple_has_no_duplicate_end():
    assert sampling.checkpoint_miles(250, 25)[-2:] == [225, 250]


def test_checkpoint_miles_tiny_route():
    assert sampling.checkpoint_miles(0, 25) == [0.0]
    assert sampling.checkpoint_miles(5, 25) == [0.0, 5]


def test_interpolate_time_is_monotonic_and_exact_at_nodes():
    progress = [(0, 0), (1000, 100), (5000, 300), (9000, 900)]
    assert sampling.interpolate_time(progress, 0) == 0
    assert sampling.interpolate_time(progress, 5000) == 300
    assert sampling.interpolate_time(progress, 3000) == pytest.approx(200)
    assert sampling.interpolate_time(progress, 99999) == 900
    times = [sampling.interpolate_time(progress, d) for d in range(0, 9001, 250)]
    assert times == sorted(times)


def test_proportional_progress_fallback():
    progress = sampling.proportional_progress(10_000, 1000)
    assert sampling.interpolate_time(progress, 2500) == pytest.approx(250)


def test_point_at_fraction_and_cumulative_miles():
    geometry = [[-90.0, 40.0], [-89.0, 40.0], [-88.0, 40.0]]
    cum = sampling.cumulative_miles(geometry)
    assert cum[0] == 0 and cum[2] > cum[1] > 0
    lat, lon, _ = sampling.point_at_fraction(geometry, cum, 0.5)
    assert lon == pytest.approx(-89.0, abs=0.01)
    lat, lon, _ = sampling.point_at_fraction(geometry, cum, 1.0)
    assert lon == pytest.approx(-88.0)


def test_simplify_geometry_keeps_endpoints():
    geometry = [[i * 0.001, 0.0] for i in range(5000)]
    thin = sampling.simplify_geometry(geometry, 1000)
    assert len(thin) <= 1001
    assert thin[0] == geometry[0] and thin[-1] == geometry[-1]
