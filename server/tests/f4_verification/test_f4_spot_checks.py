"""CHG-003 spot-checks and CHG-002/003 reversal in Feature 4.

Seed data (app/features/f2_record_collection/seed.py): three auto-verified
records on boat HC-14; the 48 kg one is waiting for a spot-check.
"""

from datetime import timedelta

from sqlmodel import select

from app.core.clock import utc_now
from app.core.rewards import crew_earnings
from app.features.f1_accounts.models import User
from app.features.f2_record_collection.models import Record
from app.features.f5_fleet_boats.models import Boat


def sign_in(client, username="smendes"):
    return client.post("/api/auth/login", json={"username": username, "password": "password123"})


def waiting_spot_check(db):
    return db.exec(select(Record).where(Record.spot_check, Record.spot_checked_at.is_(None))).one()


def test_spot_check_list_shows_auto_verified_records_waiting(f4_client, db):
    sign_in(f4_client)
    rows = f4_client.get("/api/verify/spot-checks").json()
    assert [r["id"] for r in rows] == [waiting_spot_check(db).id]
    assert rows[0]["autoVerified"] is True and rows[0]["spotCheck"] is True
    assert "50 kg" in rows[0]["verifiedRule"] and rows[0]["reviewedBy"] == "Auto verification"


def test_confirm_keeps_record_verified_and_clears_the_list(f4_client, db):
    sign_in(f4_client)
    record_id = waiting_spot_check(db).id
    confirmed = f4_client.post(f"/api/records/{record_id}/spot-check/confirm")
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "VERIFIED" and confirmed.json()["spotCheckedAt"]
    assert f4_client.get("/api/verify/spot-checks").json() == []
    assert f4_client.post(f"/api/records/{record_id}/spot-check/confirm").status_code == 409  # only once


def test_reject_spot_check_reverses_record_and_blocks_boat(f4_client, db):
    sign_in(f4_client)
    record = waiting_spot_check(db)
    assert f4_client.post(f"/api/records/{record.id}/spot-check/reject", json={"reason": "  "}).status_code == 400
    rejected = f4_client.post(f"/api/records/{record.id}/spot-check/reject",
                              json={"reason": "Scale not visible in the photo"})
    assert rejected.status_code == 200
    data = rejected.json()
    assert data["status"] == "REJECTED" and data["reversedBy"] == "Sofia Mendes"
    assert data["reversalReason"] == "Scale not visible in the photo"
    db.expire_all()
    boat = db.get(Boat, record.boat_id)
    assert boat.auto_verify_blocked_until > utc_now() + timedelta(days=29)


def test_reverse_verified_record_also_reverses_the_reward(f4_client, db):
    sign_in(f4_client)
    marco = db.exec(select(User).where(User.username == "mreyes")).one()
    record = db.exec(select(Record).where(Record.crew_id == marco.id, Record.status == "VERIFIED",
                                          Record.auto_verified.is_(False))).first()
    before = crew_earnings(db, marco.id)["to_date"]
    assert f4_client.post(f"/api/records/{record.id}/reverse", json={}).status_code == 400  # reason needed
    reversed_ = f4_client.post(f"/api/records/{record.id}/reverse", json={"reason": "Weight typed wrong"})
    assert reversed_.status_code == 200 and reversed_.json()["status"] == "REJECTED"
    db.expire_all()
    assert crew_earnings(db, marco.id)["to_date"] < before  # reward reversed (CHG-002)
    assert f4_client.post(f"/api/records/{record.id}/reverse", json={"reason": "again"}).status_code == 409


def test_pending_record_cannot_be_reversed(f4_client, db):
    sign_in(f4_client)
    pending = db.exec(select(Record).where(Record.status == "PENDING")).first()
    assert f4_client.post(f"/api/records/{pending.id}/reverse", json={"reason": "x"}).status_code == 409


def test_only_sponsor_can_use_spot_checks_and_reverse(f4_client, db):
    record_id = waiting_spot_check(db).id
    assert f4_client.get("/api/verify/spot-checks").status_code == 401
    for username in ["mreyes", "admin"]:
        sign_in(f4_client, username)
        assert f4_client.get("/api/verify/spot-checks").status_code == 403
        assert f4_client.post(f"/api/records/{record_id}/spot-check/confirm").status_code == 403
        assert f4_client.post(f"/api/records/{record_id}/reverse", json={"reason": "x"}).status_code == 403
