"""CHG-004: admins manage the landing site list (GET/POST/PATCH /api/admin/landing-sites)."""

import pytest
from fastapi.testclient import TestClient

from app.core.evidence import within_landing_site
from app.main import app

NEW_SITE = {"name": "Patong Pier", "kind": "PIER", "latitude": 7.8961, "longitude": 98.2950}


def signed_in(username):
    client = TestClient(app, base_url="https://testserver")
    client.post("/api/auth/login", json={"username": username, "password": "password123"})
    return client


@pytest.fixture
def admin():
    return signed_in("admin")


def test_list_sites_active_first_with_record_counts(admin):
    sites = admin.get("/api/admin/landing-sites").json()
    assert [s["active"] for s in sites] == [True, True, True, False]  # seed: 3 active, 1 inactive
    assert sum(s["records"] for s in sites) > 0  # seed records are linked to sites


def test_add_site_and_it_counts_for_the_100_m_check(admin, db):
    assert within_landing_site(db, NEW_SITE["latitude"], NEW_SITE["longitude"])[0] is None
    created = admin.post("/api/admin/landing-sites", json=NEW_SITE)
    assert created.status_code == 201
    assert created.json() | {"id": 0} == {**NEW_SITE, "id": 0, "active": True, "records": 0}
    site, metres = within_landing_site(db, NEW_SITE["latitude"] + 0.0005, NEW_SITE["longitude"])  # ~55 m away
    assert site is not None and site.name == "Patong Pier" and metres < 100


def test_turn_site_off_removes_it_from_the_check(admin, db):
    site_id = admin.post("/api/admin/landing-sites", json=NEW_SITE).json()["id"]
    turned_off = admin.patch(f"/api/admin/landing-sites/{site_id}", json={"active": False})
    assert turned_off.status_code == 200 and turned_off.json()["active"] is False
    assert within_landing_site(db, NEW_SITE["latitude"], NEW_SITE["longitude"])[0] is None


def test_site_rules(admin):
    assert admin.post("/api/admin/landing-sites", json={**NEW_SITE, "kind": "BEACH"}).status_code == 400
    assert admin.post("/api/admin/landing-sites", json={**NEW_SITE, "latitude": 95}).status_code == 422
    assert admin.post("/api/admin/landing-sites", json={**NEW_SITE, "name": "Chalong Pier"}).status_code == 409
    assert admin.patch("/api/admin/landing-sites/9999", json={"active": False}).status_code == 404


def test_only_admin_can_manage_sites():
    assert TestClient(app, base_url="https://testserver").get("/api/admin/landing-sites").status_code == 401
    for username in ["mreyes", "smendes"]:
        client = signed_in(username)
        assert client.get("/api/admin/landing-sites").status_code == 403
        assert client.post("/api/admin/landing-sites", json=NEW_SITE).status_code == 403
        assert client.patch("/api/admin/landing-sites/1", json={"active": False}).status_code == 403
