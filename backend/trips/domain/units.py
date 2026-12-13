"""Unit conversions. Provider units are mapped explicitly; unknown units raise."""

M_PER_MILE = 1609.344
LB_PER_KG = 2.20462262185


class UnitError(ValueError):
    pass


def lb_to_kg(pounds: float) -> float:
    return pounds / LB_PER_KG


def meters_to_miles(meters: float) -> float:
    return meters / M_PER_MILE


def miles_to_meters(miles: float) -> float:
    return miles * M_PER_MILE


# Open-Meteo labels miles per hour as "mp/h".
_TO_MPH = {
    "mp/h": 1.0,
    "mph": 1.0,
    "km/h": 0.621371192,
    "m/s": 2.236936292,
    "kn": 1.150779448,
}

_TO_INCH = {
    "inch": 1.0,
    "in": 1.0,
    "mm": 1.0 / 25.4,
    "cm": 1.0 / 2.54,
}


def to_mph(value: float, unit: str) -> float:
    try:
        return value * _TO_MPH[unit]
    except KeyError:
        raise UnitError(f"Unknown wind speed unit: {unit!r}") from None


def to_inch(value: float, unit: str) -> float:
    try:
        return value * _TO_INCH[unit]
    except KeyError:
        raise UnitError(f"Unknown length unit: {unit!r}") from None
