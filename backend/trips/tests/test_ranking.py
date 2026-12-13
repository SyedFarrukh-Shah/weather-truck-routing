from trips.domain import ranking


def route(rid, duration, severe=0.0, high=0.0, no_travel=0.0, avg=0.5, unavailable=0.0):
    return {
        "id": rid,
        "label": f"Route {rid}",
        "duration_s": duration,
        "summary": {
            "miles_by_level": {"low": 100.0, "moderate": 0.0, "high": high, "severe": severe, "no_travel": no_travel},
            "avg_risk": avg,
            "unavailable_miles": unavailable,
        },
    }


def test_fewest_severe_miles_wins_over_everything_below():
    a = route("A", 3000, severe=10, high=0, avg=0.1)
    b = route("B", 9000, severe=0, high=99, avg=2.0)
    assert ranking.apply_ranking([a, b]) == "B"


def test_high_miles_break_severe_ties():
    a = route("A", 3000, high=20)
    b = route("B", 9000, high=10)
    assert ranking.apply_ranking([a, b]) == "B"


def test_average_risk_then_travel_time():
    a = route("A", 3000, avg=0.9)
    b = route("B", 9000, avg=0.3)
    assert ranking.apply_ranking([a, b]) == "B"
    c = route("C", 9000, avg=0.5)
    d = route("D", 4000, avg=0.5)
    assert ranking.apply_ranking([c, d]) == "D"


def test_float_noise_does_not_beat_travel_time():
    a = route("A", 5000, severe=10.04, avg=0.501)
    b = route("B", 6000, severe=10.0, avg=0.499)
    # severe rounds to 10.0 for both and avg to 0.50 for both -> faster A wins
    assert ranking.apply_ranking([a, b]) == "A"


def test_no_travel_miles_rank_first_and_flag_route():
    a = route("A", 3000, no_travel=5, severe=0)
    b = route("B", 9000, severe=40)
    assert ranking.apply_ranking([a, b]) == "B"
    assert a["summary"]["not_recommended"] is True
    assert b["summary"]["not_recommended"] is False


def test_rank_and_reasons_are_filled():
    a, b = route("A", 3000, high=5), route("B", 3000, high=1)
    ranking.apply_ranking([a, b])
    assert b["summary"]["rank"] == 1 and a["summary"]["rank"] == 2
    assert any("High miles" in r for r in b["summary"]["reasons"])


def test_summarize_never_counts_unavailable_as_low():
    cps = [
        {"segment_miles": 10, "level": "low"},
        {"segment_miles": 10, "level": "severe"},
        {"segment_miles": 5, "level": None},
    ]
    s = ranking.summarize(cps)
    assert s["miles_by_level"]["low"] == 10
    assert s["unavailable_miles"] == 5
    assert s["avg_risk"] == 1.5  # (0*10 + 3*10) / 20


def test_unknown_forecast_ranks_after_a_fully_forecast_route():
    a = route("A", 3000, unavailable=200)
    b = route("B", 9000, severe=40)
    assert ranking.apply_ranking([a, b]) == "B"
