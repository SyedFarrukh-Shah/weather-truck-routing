"""Route summaries and the recommendation.

Order (decisions D4 and D14): No Travel miles, miles without a forecast, Severe
miles, High miles, average risk, then travel time. The spec lists the last four.
No Travel comes first because it is worse than Severe, and unknown miles come
next so a route cannot look safe just because its weather is not known.
"""

from .risk import LEVEL_INDEX, LEVEL_NAMES

CRITERIA = ("No Travel miles", "miles without a forecast", "Severe miles", "High miles", "average risk", "travel time")
AVG_RISK, TRAVEL_TIME = 4, 5


def summarize(checkpoints: list) -> dict:
    """Mile-weighted summary. Checkpoints without a forecast are reported, never counted as Low."""
    miles_by_level = {name: 0.0 for name in LEVEL_NAMES}
    unavailable = 0.0
    weighted = 0.0
    covered = 0.0
    for cp in checkpoints:
        seg = cp["segment_miles"]
        if cp["level"] is None:
            unavailable += seg
            continue
        miles_by_level[cp["level"]] += seg
        weighted += LEVEL_INDEX[cp["level"]] * seg
        covered += seg
    return {
        "miles_by_level": {k: round(v, 1) for k, v in miles_by_level.items()},
        "avg_risk": round(weighted / covered, 2) if covered else 0.0,
        "unavailable_miles": round(unavailable, 1),
    }


def rank_key(route: dict) -> tuple:
    """Smaller is better. Values are rounded so float noise cannot beat travel time."""
    s = route["summary"]
    m = s["miles_by_level"]
    return (
        round(m["no_travel"], 1),
        round(s["unavailable_miles"], 1),
        round(m["severe"], 1),
        round(m["high"], 1),
        round(s["avg_risk"], 2),
        int(route["duration_s"]),
    )


def _fmt(criterion: int, value: float) -> str:
    if criterion == AVG_RISK:
        return f"{value:.2f}"
    if criterion == TRAVEL_TIME:
        return f"{round(value / 60)} min"
    return f"{value:.1f}"


def _decisive_index(a: tuple, b: tuple):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return None


def apply_ranking(routes: list) -> str:
    """Add rank, reasons and not_recommended to each route's summary; return the best id."""
    ordered = sorted(routes, key=rank_key)
    best = ordered[0]
    best_key = rank_key(best)

    for position, route in enumerate(ordered, start=1):
        summary = route["summary"]
        summary["rank"] = position
        summary["not_recommended"] = summary["miles_by_level"]["no_travel"] > 0
        reasons = []
        if summary["not_recommended"]:
            reasons.append(f"{summary['miles_by_level']['no_travel']:.1f} miles of No Travel weather")
        if route is best:
            runner_up = ordered[1] if len(ordered) > 1 else None
            if runner_up is None:
                reasons.append("Only route available")
            else:
                key = rank_key(route)
                idx = _decisive_index(key, rank_key(runner_up))
                if idx is None:
                    reasons.append("Ties on every rule; listed first")
                elif idx == TRAVEL_TIME:
                    reasons.append(
                        f"Same weather risk as {runner_up['label']}, but faster "
                        f"({_fmt(idx, key[idx])} vs {_fmt(idx, rank_key(runner_up)[idx])})"
                    )
                else:
                    reasons.append(
                        f"Fewer {CRITERIA[idx]} than {runner_up['label']} "
                        f"({_fmt(idx, key[idx])} vs {_fmt(idx, rank_key(runner_up)[idx])})"
                    )
        else:
            key = rank_key(route)
            idx = _decisive_index(best_key, key)
            if idx is not None:
                if idx == TRAVEL_TIME:
                    reasons.append(
                        f"Same weather risk as {best['label']}, but slower "
                        f"({_fmt(idx, key[idx])} vs {_fmt(idx, best_key[idx])})"
                    )
                else:
                    reasons.append(
                        f"More {CRITERIA[idx]} than {best['label']} "
                        f"({_fmt(idx, key[idx])} vs {_fmt(idx, best_key[idx])})"
                    )
        if summary["unavailable_miles"] > 0:
            reasons.append(f"{summary['unavailable_miles']:.1f} miles beyond the forecast window")
        summary["reasons"] = reasons

    return best["id"]
