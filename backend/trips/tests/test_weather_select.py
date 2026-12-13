from datetime import datetime, timedelta, timezone

from trips.domain.weather_select import HourlySeries, covering_index, nearest_index, weather_at

START = datetime(2026, 12, 12, 0, 0, tzinfo=timezone.utc)


def series(n=48):
    times = [START + timedelta(hours=i) for i in range(n)]
    return HourlySeries(
        times=times,
        wind=[float(i) for i in range(n)],
        gust=[float(i) + 10 for i in range(n)],
        rain=[i / 100 for i in range(n)],
        snow=[i / 10 for i in range(n)],
    )


def test_wind_uses_nearest_hour_precip_uses_covering_hour():
    s = series()
    eta = START + timedelta(hours=14, minutes=20)
    assert nearest_index(s, eta) == 14
    assert covering_index(s, eta) == 15
    sample = weather_at(s, eta)
    assert sample.wind_mph == 14.0
    assert sample.rain_in_hr == 0.15
    assert sample.snow_in_hr == 1.5


def test_exact_hour_uses_that_hour():
    s = series()
    eta = START + timedelta(hours=10)
    assert nearest_index(s, eta) == 10 and covering_index(s, eta) == 10


def test_outside_window_is_unavailable_not_low():
    s = series(24)
    assert weather_at(s, START + timedelta(hours=40)) is None
    assert weather_at(s, START - timedelta(hours=5)) is None


def test_missing_values_are_unavailable():
    s = series()
    s.wind[5] = None
    assert weather_at(s, START + timedelta(hours=5)) is None


def test_values_are_rounded_to_display_precision():
    s = series()
    s.wind[5] = 24.96
    s.rain[5] = 0.09996
    sample = weather_at(s, START + timedelta(hours=5))
    assert sample.wind_mph == 25.0
    assert sample.rain_in_hr == 0.1
