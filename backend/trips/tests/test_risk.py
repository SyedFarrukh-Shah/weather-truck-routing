import pytest

from trips.domain import risk
from trips.domain.risk import HIGH, LOW, MODERATE, NO_TRAVEL, SEVERE


@pytest.mark.parametrize(
    "mph,expected",
    [
        (0, LOW),
        (24.9, LOW),
        (25, MODERATE),
        (34.9, MODERATE),
        (35, HIGH),
        (44.9, HIGH),
        (45, SEVERE),
        (54.9, SEVERE),
        (55, NO_TRAVEL),
        (80, NO_TRAVEL),
    ],
)
def test_wind_levels(mph, expected):
    assert risk.classify_wind(mph) == expected


@pytest.mark.parametrize(
    "rain,expected",
    [
        (0.09, LOW),
        (0.10, MODERATE),
        (0.24, MODERATE),
        (0.25, HIGH),
        (0.49, HIGH),
        (0.50, SEVERE),
        (1.00, SEVERE),
        (1.01, NO_TRAVEL),
    ],
)
def test_rain_levels(rain, expected):
    assert risk.classify_rain(rain) == expected


@pytest.mark.parametrize(
    "snow,expected",
    [
        (0.4, LOW),
        (0.5, MODERATE),
        (0.99, MODERATE),
        (1.0, HIGH),
        (1.99, HIGH),
        (2.0, SEVERE),
        (3.0, SEVERE),
        (3.01, NO_TRAVEL),
    ],
)
def test_snow_levels(snow, expected):
    assert risk.classify_snow(snow) == expected


@pytest.mark.parametrize(
    "mph,load,expected",
    [
        (40, 40_000, HIGH),
        (40, 40_001, SEVERE),
        (50, 30_000, SEVERE),
        (50, 30_001, NO_TRAVEL),
        (60, 1, NO_TRAVEL),
        (55, 5_000, NO_TRAVEL),
        (20, 80_000, LOW),
        (30, 80_000, MODERATE),
    ],
)
def test_load_rules(mph, load, expected):
    assert risk.assess(mph, 0, 0, load).wind == expected


def test_load_rules_never_lower_a_level():
    for mph in range(0, 70):
        base = risk.classify_wind(mph)
        for load in (1, 30_000, 30_001, 40_000, 40_001, 100_000):
            assert risk.apply_load_rules(mph, load, base) >= base


def test_worst_variable_wins():
    a = risk.assess(wind_mph=10, rain_in_hr=0.3, snow_in_hr=2.5, load_lbs=10_000)
    assert (a.wind, a.rain, a.snow) == (LOW, HIGH, SEVERE)
    assert a.level == SEVERE


def test_load_adjusted_flag():
    assert risk.assess(40, 0, 0, 41_000).load_adjusted is True
    assert risk.assess(40, 0, 0, 20_000).load_adjusted is False
