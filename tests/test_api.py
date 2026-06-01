"""API tests using FastAPI's TestClient.

The service singleton is pointed at the session-scoped trained model directory
so the endpoints return real predictions.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(trained_model_dir):
    """A TestClient whose service is loaded from the trained temp models."""
    from api import main

    main.service = main.MediaBuyingService(trained_model_dir).load()
    with TestClient(main.app) as test_client:
        yield test_client


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["models_loaded"] is True


def test_options(client):
    resp = client.get("/options")
    assert resp.status_code == 200
    assert "Instagram" in resp.json()["platforms"]


def _payload():
    return {
        "platform": "Instagram", "budget": 500.0, "objective": "Sales",
        "audience_age": 28, "gender": "All", "location": "US",
        "ad_type": "Video", "industry": "E-commerce", "day": "Saturday", "hour": 20,
    }


def test_predict_endpoint(client):
    resp = client.post("/predict", json=_payload())
    assert resp.status_code == 200
    body = resp.json()
    assert body["ctr"] >= 0
    assert body["engagement"]["total"] >= 0


def test_score_endpoint(client):
    resp = client.post("/score", json=_payload())
    assert resp.status_code == 200
    body = resp.json()
    assert 0 <= body["score"] <= 100
    assert body["rating"] in {"Excellent", "Good", "Average", "Weak"}


def test_analyze_endpoint(client):
    resp = client.post("/analyze", json=_payload())
    assert resp.status_code == 200
    body = resp.json()
    assert {"prediction", "score", "recommendations"} <= set(body)


def test_validation_error_on_bad_budget(client):
    bad = _payload()
    bad["budget"] = -5
    resp = client.post("/analyze", json=bad)
    assert resp.status_code == 422  # pydantic validation
