from trips.domain.overlap import is_same_route, shared_fraction


def line(lat=40.0, n=50):
    return [[-100.0 + i * 0.05, lat] for i in range(n)]


def test_identical_routes_are_the_same():
    assert is_same_route(line(), line())


def test_parallel_roads_far_apart_are_different():
    assert shared_fraction(line(), line(lat=40.3)) == 0
    assert not is_same_route(line(), line(lat=40.3))


def test_small_exit_difference_is_still_the_same_route():
    other = line()
    other[25] = [other[25][0], 40.03]
    assert is_same_route(line(), other)
