"""CHG-002: admins set a reward rate per kg for each material (GET/POST /api/admin/reward-rates)."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.clock import to_thailand, utc_now
from app.main import app


def signed_in(username):
    client = TestClient(app, base_url="https://testserver")
    client.post("/api/auth/login", json={"username": username, "password": "password123"})
    return client


def today():
    return to_thailand(utc_now()).date()


@pytest.fixture
def admin():
    return signed_in("admin")


def test_list_rates_marks_the_current_rate(admin):
    rates = admin.get("/api/admin/reward-rates").json()
    pet = [r for r in rates if r["material"] == "PET_BOTTLES"]
    assert [r["rate_thb_per_kg"] for r in pet] == [8, 7]  # newest first (seed: 7 -> 8)
    assert [r["current"] for r in pet] == [True, False]
    assert sum(r["current"] for r in rates) == 5  # one current rate per material


def test_add_future_rate_keeps_today_rate_current(admin):
    future = today() + timedelta(days=7)
    created = admin.post("/api/admin/reward-rates",
                         json={"material": "PET_BOTTLES", "rate_thb_per_kg": 9, "valid_from": future.isoformat()})
    assert created.status_code == 201
    assert created.json()["current"] is False  # starts next week
    current = [r for r in admin.get("/api/admin/reward-rates").json() if r["material"] == "PET_BOTTLES" and r["current"]]
    assert current[0]["rate_thb_per_kg"] == 8


def test_rate_from_today_becomes_current(admin):
    created = admin.post("/api/admin/reward-rates",
                         json={"material": "MIXED", "rate_thb_per_kg": 4.5, "valid_from": today().isoformat()})
    assert created.status_code == 201 and created.json()["current"] is True


def test_rate_rules(admin):
    body = {"material": "PET_BOTTLES", "rate_thb_per_kg": 9, "valid_from": today().isoformat()}
    yesterday = (today() - timedelta(days=1)).isoformat()
    assert admin.post("/api/admin/reward-rates", json={**body, "valid_from": yesterday}).status_code == 400
    assert admin.post("/api/admin/reward-rates", json={**body, "material": "GLASS"}).status_code == 400
    assert admin.post("/api/admin/reward-rates", json={**body, "rate_thb_per_kg": 0}).status_code == 422
    assert admin.post("/api/admin/reward-rates", json=body).status_code == 201
    assert admin.post("/api/admin/reward-rates", json=body).status_code == 409  # same material + date


def test_only_admin_can_use_reward_rates():
    assert TestClient(app, base_url="https://testserver").get("/api/admin/reward-rates").status_code == 401
    for username in ["mreyes", "smendes"]:
        client = signed_in(username)
        assert client.get("/api/admin/reward-rates").status_code == 403
        assert client.post("/api/admin/reward-rates",
                           json={"material": "MIXED", "rate_thb_per_kg": 5, "valid_from": today().isoformat()}).status_code == 403
