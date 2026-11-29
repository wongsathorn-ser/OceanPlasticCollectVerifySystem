"""CHG-002: total payout per boat on the sponsor fleet overview (GET /api/fleet/summary)."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import select

from app.core.clock import utc_now
from app.features.f1_accounts.models import User
from app.features.f2_record_collection.models import Record, make_record_number
from app.features.f5_fleet_boats.models import Boat
from app.main import app


@pytest.fixture
def sponsor():
    """Signed in as the sponsor (the fleet overview is SPONSOR_MANAGEMENT only)."""
    client = TestClient(app, base_url="https://testserver")
    client.post("/api/auth/login", json={"username": "smendes", "password": "password123"})
    return client


def add_record(db, boat, weight, material, status):
    crew = db.exec(select(User).where(User.username == "jperet")).one()
    record = Record(boat_id=boat.id, crew_id=crew.id, weight_kg=weight, material=material, status=status,
                    latitude=7.8216, longitude=98.3415, recorded_at=utc_now())
    db.add(record)
    db.flush()
    record.record_number = make_record_number(record.id)
    db.commit()


def test_payout_per_boat_counts_only_verified_records(sponsor, db):
    boat = Boat(code="PAY-1", name="Payout Boat", capacity_kg=500)
    db.add(boat)
    db.commit()
    db.refresh(boat)
    add_record(db, boat, 10, "FISHING_NET_ROPE", "VERIFIED")  # 10 kg x 12 THB = 120
    add_record(db, boat, 5, "PET_BOTTLES", "VERIFIED")        # 5 kg x 8 THB = 40
    add_record(db, boat, 50, "PET_BOTTLES", "PENDING")        # not paid yet
    add_record(db, boat, 50, "PET_BOTTLES", "REJECTED")       # earns nothing

    data = sponsor.get("/api/fleet/summary", params={"period": "month"}).json()
    row = next(b for b in data["boats_by_verified"] if b["code"] == "PAY-1")
    assert row["payout_thb"] == 160
    assert data["total_payout_thb"] == round(sum(b["payout_thb"] for b in data["boats_by_verified"]), 2)
