from datetime import datetime, timedelta, timezone

import pytest
from rest_framework.test import APIClient

from trips.domain.weather_select import HourlySeries
from trips.providers import routing, weather


def future_iso(hours=3):
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()


def fake_series(wind=10.0, rain=0.0, snow=0.0, days=3):
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    times = [start + timedelta(hours=i) for i in range(24 * days)]
    n = len(times)
    return HourlySeries(times=times, wind=[wind] * n, gust=[wind + 8] * n, rain=[rain] * n, snow=[snow] * n)


def straight_route(distance_m=300_000, duration_s=14_400, lat=40.0, lon0=-95.0, lon1=-92.0):
    n = 50
    geometry = [[lon0 + (lon1 - lon0) * i / (n - 1), lat] for i in range(n)]
    return routing.RawRoute(geometry=geometry, distance_m=distance_m, duration_s=duration_s)


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def mocked_providers(monkeypatch):
    routes = [straight_route(), straight_route(310_000, 15_000, lat=40.2), straight_route(330_000, 16_000, lat=40.4)]
    monkeypatch.setattr(routing, "calculate_routes", lambda *a, **k: list(routes))
    monkeypatch.setattr(weather, "fetch_series", lambda points, days: {p: fake_series() for p in points})
    return routes


BODY = lambda **over: {  # noqa: E731
    "origin": {"name": "A", "lat": 40.0, "lon": -95.0},
    "destination": {"name": "B", "lat": 40.0, "lon": -92.0},
    "departure_time": future_iso(),
    "load_lbs": 42_000,
    "interval_miles": 25,
    **over,
}


def test_plan_response_shape(client, mocked_providers):
    r = client.post("/api/plan", BODY(), format="json")
    assert r.status_code == 200, r.content
    data = r.json()
    assert len(data["routes"]) == 3
    assert data["recommended_route_id"] in {x["id"] for x in data["routes"]}
    route = data["routes"][0]
    assert {"geometry", "summary", "checkpoints", "distance_miles", "duration_s", "arrival_time"} <= set(route)
    cp = route["checkpoints"][0]
    assert cp["mile"] == 0 and cp["forecast_available"] is True
    assert set(cp["levels"]) == {"wind", "rain", "snow"}
    assert data["corridor"]["points"]


def test_plan_checkpoint_miles_sum_to_distance(client, mocked_providers):
    data = client.post("/api/plan", BODY(), format="json").json()
    for route in data["routes"]:
        assert sum(c["segment_miles"] for c in route["checkpoints"]) == pytest.approx(route["distance_miles"], abs=0.2)


def test_heavy_load_in_high_wind_is_severe(client, monkeypatch, mocked_providers):
    monkeypatch.setattr(weather, "fetch_series", lambda points, days: {p: fake_series(wind=40.0) for p in points})
    heavy = client.post("/api/plan", BODY(load_lbs=45_000), format="json").json()
    light = client.post("/api/plan", BODY(load_lbs=20_000), format="json").json()
    assert heavy["routes"][0]["checkpoints"][0]["level"] == "severe"
    assert light["routes"][0]["checkpoints"][0]["level"] == "high"


@pytest.mark.parametrize(
    "override",
    [
        {"load_lbs": 0},
        {"load_lbs": "heavy"},
        {"interval_miles": 30},
        {"departure_time": "not a date"},
        {"departure_time": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()},
        {"departure_time": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()},
        {"origin": ""},
        {"origin": {"lat": 100, "lon": 0}},
    ],
)
def test_plan_validation_errors(client, mocked_providers, override):
    assert client.post("/api/plan", BODY(**override), format="json").status_code == 400


def test_plan_reports_provider_failure(client, monkeypatch):
    from trips.errors import ProviderError

    def boom(*a, **k):
        raise ProviderError("The routing service could not be reached.", 502, "routing_unreachable")

    monkeypatch.setattr(routing, "calculate_routes", boom)
    r = client.post("/api/plan", BODY(), format="json")
    assert r.status_code == 502 and r.json()["code"] == "routing_unreachable"


def test_synthesizes_missing_routes(client, monkeypatch):
    calls = []

    def fake(origin, destination, weight, via=None, max_alternatives=2):
        calls.append(via)
        if via is None:
            return [straight_route()]
        return [straight_route(320_000 + 10_000 * len(calls), 15_500 + 600 * len(calls), lat=40.0 + 0.1 * len(calls))]

    monkeypatch.setattr(routing, "calculate_routes", fake)
    monkeypatch.setattr(weather, "fetch_series", lambda points, days: {p: fake_series() for p in points})
    data = client.post("/api/plan", BODY(), format="json").json()
    assert len(data["routes"]) == 3
    assert [r["synthesized"] for r in data["routes"]] == [False, True, True]


def test_heatmap_grid_shape(client, monkeypatch):
    monkeypatch.setattr(
        weather, "fetch_series", lambda points, days: {p: fake_series(wind=30.0, days=7) for p in points}
    )
    body = {
        "corridor": {"points": [[-95.0, 40.0], [-94.0, 40.1]], "start_time": future_iso(2)},
        "load_lbs": 10_000,
    }
    data = client.post("/api/heatmap", body, format="json").json()
    assert data["hours"] == 49
    assert len(data["risk"]) == 2 and len(data["risk"][0]) == 49
    assert data["risk"][0][0] == 1  # 30 mph is Moderate


def test_heatmap_marks_hours_beyond_forecast_as_unavailable(client, monkeypatch):
    monkeypatch.setattr(weather, "fetch_series", lambda points, days: {p: fake_series(days=1) for p in points})
    body = {"corridor": {"points": [[-95.0, 40.0]], "start_time": future_iso(1)}, "load_lbs": 10_000}
    data = client.post("/api/heatmap", body, format="json").json()
    assert data["risk"][0][48] is None


def test_heatmap_rejects_too_many_points(client):
    body = {"corridor": {"points": [[-95.0, 40.0]] * 251, "start_time": future_iso()}, "load_lbs": 1000}
    assert client.post("/api/heatmap", body, format="json").status_code == 400


def test_geocode_short_query_returns_empty(client):
    assert client.get("/api/geocode?q=ab").json() == {"results": []}


def test_routing_uses_cargo_plus_tare_weight(client, monkeypatch, mocked_providers):
    weights = []

    def fake(origin, destination, weight_kg, via=None, max_alternatives=2):
        weights.append(weight_kg)
        return list(mocked_providers)

    monkeypatch.setattr(routing, "calculate_routes", fake)
    data = client.post("/api/plan", BODY(load_lbs=42_000), format="json").json()
    assert data["routing_weight_lbs"] == 77_000
    assert weights[0] == pytest.approx(34_927, abs=1)


def test_travel_not_advised_when_every_route_has_no_travel(client, monkeypatch, mocked_providers):
    monkeypatch.setattr(weather, "fetch_series", lambda points, days: {p: fake_series(wind=60.0) for p in points})
    data = client.post("/api/plan", BODY(), format="json").json()
    assert data["travel_advised"] is False


def test_trip_over_the_weather_budget_is_rejected(client, settings, mocked_providers):
    settings.WEATHER_LOCATION_BUDGET = 110
    r = client.post("/api/plan", BODY(interval_miles=10), format="json")
    assert r.status_code == 422 and r.json()["code"] == "trip_too_large"


def test_openapi_schema_lists_the_endpoints(client):
    r = client.get("/api/schema", HTTP_ACCEPT="application/vnd.oai.openapi+json")
    assert r.status_code == 200
    assert {"/api/health", "/api/geocode", "/api/plan", "/api/heatmap"} <= set(r.json()["paths"])


def test_swagger_page_renders(client):
    r = client.get("/api/docs")
    assert r.status_code == 200 and b"swagger" in r.content.lower()
