"""F5 role checks: who may call the boats and fleet endpoints (spec section 3)."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

NEW_BOAT = {"code": "AC-01", "name": "Access Test", "capacity_kg": 300}


def signed_in(username):
    client = TestClient(app, base_url="https://testserver")
    if username:
        client.post("/api/auth/login", json={"username": username, "password": "password123"})
    return client


@pytest.mark.parametrize("path", ["/api/boats", "/api/fleet/summary", "/api/fleet/boats/1"])
def test_guest_gets_401(path):
    assert signed_in(None).get(path).status_code == 401


def test_every_signed_in_role_can_list_boats():
    for username in ["mreyes", "smendes", "admin"]:  # crews choose a boat in F2
        assert signed_in(username).get("/api/boats").status_code == 200


def test_only_admin_can_add_or_edit_boats():
    for username in ["mreyes", "smendes"]:
        client = signed_in(username)
        assert client.post("/api/boats", json=NEW_BOAT).status_code == 403
        assert client.patch("/api/boats/1", json={"active": False}).status_code == 403
    admin = signed_in("admin")
    created = admin.post("/api/boats", json=NEW_BOAT)
    assert created.status_code == 201
    assert admin.patch(f"/api/boats/{created.json()['id']}", json={"active": False}).status_code == 200


def test_only_sponsor_sees_the_fleet_dashboard():
    for username in ["mreyes", "admin"]:
        client = signed_in(username)
        assert client.get("/api/fleet/summary").status_code == 403
        assert client.get("/api/fleet/boats/1").status_code == 403
    sponsor = signed_in("smendes")
    assert sponsor.get("/api/fleet/summary").status_code == 200
    assert sponsor.get("/api/fleet/boats/1").status_code == 200
