import pytest

from trips.domain import units


def test_lb_to_kg():
    assert units.lb_to_kg(42_000) == pytest.approx(19_051, abs=1)


def test_open_meteo_wind_unit_label():
    assert units.to_mph(10, "mp/h") == 10
    assert units.to_mph(10, "km/h") == pytest.approx(6.21, abs=0.01)


def test_unknown_unit_raises():
    with pytest.raises(units.UnitError):
        units.to_inch(1, "furlongs")
