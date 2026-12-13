"""Risk classification: thresholds, load rules and combining.

A value that sits exactly on a boundary goes to the higher level (decision D9),
except where the spec writes the upper level as a strict inequality
(rain > 1.00 and snow > 3.0 are No Travel, so 1.00 and 3.0 stay Severe).
"""

from dataclasses import dataclass

LOW, MODERATE, HIGH, SEVERE, NO_TRAVEL = range(5)
LEVEL_NAMES = ("low", "moderate", "high", "severe", "no_travel")
LEVEL_INDEX = {name: i for i, name in enumerate(LEVEL_NAMES)}

# Load rule limits (pounds).
HEAVY_LOAD_LBS = 30_000
VERY_HEAVY_LOAD_LBS = 40_000


@dataclass(frozen=True)
class Cut:
    """Lower bound of a level. `strict` means the value must exceed it."""

    threshold: float
    strict: bool = False

    def reached(self, value: float) -> bool:
        return value > self.threshold if self.strict else value >= self.threshold


# Cuts for Moderate, High, Severe, No Travel, in that order.
WIND_CUTS = (Cut(25), Cut(35), Cut(45), Cut(55))
RAIN_CUTS = (Cut(0.10), Cut(0.25), Cut(0.50), Cut(1.00, strict=True))
SNOW_CUTS = (Cut(0.5), Cut(1.0), Cut(2.0), Cut(3.0, strict=True))


def _classify(value: float, cuts: tuple) -> int:
    level = LOW
    for i, cut in enumerate(cuts, start=1):
        if cut.reached(value):
            level = i
    return level


def classify_wind(mph: float) -> int:
    return _classify(mph, WIND_CUTS)


def classify_rain(inches_per_hour: float) -> int:
    return _classify(inches_per_hour, RAIN_CUTS)


def classify_snow(inches_per_hour: float) -> int:
    return _classify(inches_per_hour, SNOW_CUTS)


def apply_load_rules(wind_mph: float, load_lbs: float, wind_level: int) -> int:
    """Raise the wind level for heavy loads. Load rules never lower a level."""
    if wind_mph >= 55:
        return NO_TRAVEL
    if wind_mph >= 45 and load_lbs > HEAVY_LOAD_LBS:
        return NO_TRAVEL
    if wind_mph >= 35 and load_lbs > VERY_HEAVY_LOAD_LBS:
        # 35-44 mph (45+ is handled above).
        return max(wind_level, SEVERE)
    return wind_level


def combine(*levels: int) -> int:
    """The worst variable wins."""
    return max(levels)


@dataclass(frozen=True)
class Assessment:
    wind: int
    rain: int
    snow: int
    load_adjusted: bool
    level: int

    def levels_by_name(self) -> dict:
        return {
            "wind": LEVEL_NAMES[self.wind],
            "rain": LEVEL_NAMES[self.rain],
            "snow": LEVEL_NAMES[self.snow],
        }


def assess(wind_mph: float, rain_in_hr: float, snow_in_hr: float, load_lbs: float) -> Assessment:
    base_wind = classify_wind(wind_mph)
    wind = apply_load_rules(wind_mph, load_lbs, base_wind)
    rain = classify_rain(rain_in_hr)
    snow = classify_snow(snow_in_hr)
    return Assessment(
        wind=wind,
        rain=rain,
        snow=snow,
        load_adjusted=wind != base_wind,
        level=combine(wind, rain, snow),
    )
