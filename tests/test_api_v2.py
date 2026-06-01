"""Tests for the expanded API: auth, RBAC, analytics, explain, chat, monitoring."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client(trained_model_dir, populated_db):
    """TestClient with models loaded from temp dir and a populated test DB."""
    from api import main

    main.service = main.MediaBuyingService(trained_model_dir).load()
    with TestClient(main.app) as c:
        yield c


def _token(client, email="admin@example.com", password="admin12345") -> str:
    r = client.post("/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _auth(client, email="admin@example.com", password="admin12345") -> dict:
    return {"Authorization": f"Bearer {_token(client, email, password)}"}


def test_login_and_me(client):
    headers = _auth(client)
    me = client.get("/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "admin"


def test_login_bad_credentials(client):
    r = client.post("/auth/login", data={"username": "admin@example.com", "password": "nope"})
    assert r.status_code == 401


def test_protected_endpoint_requires_auth(client):
    assert client.get("/analytics/kpis").status_code == 401


def test_analytics_kpis(client):
    r = client.get("/analytics/kpis", headers=_auth(client))
    assert r.status_code == 200
    assert r.json()["total_campaigns"] > 0


def test_analytics_geo_and_segments(client):
    h = _auth(client)
    assert client.get("/analytics/geo", headers=h).status_code == 200
    seg = client.get("/analytics/segments?n=3", headers=h)
    assert seg.status_code == 200
    assert seg.json()["n_segments"] == 3


def test_explain_endpoint(client):
    payload = {"platform": "Instagram", "budget": 500.0, "objective": "Sales",
               "audience_age": 28, "gender": "All", "location": "US", "ad_type": "Video",
               "industry": "E-commerce", "day": "Saturday", "hour": 20}
    r = client.post("/explain", headers=_auth(client), json=payload)
    assert r.status_code == 200
    assert "contributions" in r.json()


def test_ranking_endpoint(client):
    c = {"platform": "Instagram", "budget": 500.0, "objective": "Sales", "audience_age": 28,
         "gender": "All", "location": "US", "ad_type": "Video", "industry": "E-commerce",
         "day": "Saturday", "hour": 20}
    weak = {**c, "platform": "LinkedIn", "ad_type": "Text", "hour": 3}
    r = client.post("/ranking/rank", headers=_auth(client),
                    json={"campaigns": [weak, c], "objective": "score"})
    assert r.status_code == 200
    ranked = r.json()
    assert ranked[0]["rank"] == 1


def test_chat_endpoint(client):
    r = client.post("/chat", headers=_auth(client),
                    json={"question": "How do I lower CPC?", "context": ""})
    assert r.status_code == 200
    assert "answer" in r.json()


def test_rbac_viewer_cannot_manage_users(client):
    # Create a viewer via admin, then ensure the viewer is denied user mgmt.
    admin = _auth(client)
    client.post("/auth/register", headers=admin,
                json={"email": "viewer@example.com", "password": "viewer1", "role": "viewer"})
    viewer = _auth(client, "viewer@example.com", "viewer1")
    denied = client.get("/auth/users", headers=viewer)
    assert denied.status_code == 403


def test_integrations_status(client):
    r = client.get("/integrations/status")
    assert r.status_code == 200
    assert "meta" in r.json()["platforms"]


def test_monitoring_records(client):
    r = client.get("/monitoring/records", headers=_auth(client))
    assert r.status_code == 200
    assert isinstance(r.json(), list)
