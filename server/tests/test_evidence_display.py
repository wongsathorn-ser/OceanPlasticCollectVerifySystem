"""CHG-004: the plastic photo and evidence flags reach the F3 and F4 detail APIs."""

from fastapi.testclient import TestClient
from sqlmodel import select

from app.features.f2_record_collection.models import RecordFlag
from app.main import app


def signed_in(username):
    client = TestClient(app, base_url="https://testserver")
    client.post("/api/auth/login", json={"username": username, "password": "password123"})
    return client


def flagged_record(db):
    return db.exec(select(RecordFlag).where(RecordFlag.flag == "DUPLICATE_PHOTO")).one().record


def test_f3_record_detail_has_plastic_photo_and_flags(db):
    record = flagged_record(db)  # seed: Lea's pending record that reused a scale photo
    lea = signed_in("lnovak")
    detail = lea.get(f"/api/records/{record.id}").json()
    assert detail["plastic_photo_url"] == f"/api/photos/{record.id}?kind=PLASTIC"
    assert detail["flags"][0]["flag"] == "DUPLICATE_PHOTO"
    photo = lea.get(detail["plastic_photo_url"])
    assert photo.status_code == 200 and photo.headers["content-type"].startswith("image/")


def test_f4_review_has_plastic_photo_and_flags(db):
    record = flagged_record(db)
    data = signed_in("smendes").get(f"/api/verify/records/{record.id}").json()
    assert data["plasticPhotoUrl"].endswith("kind=PLASTIC")
    assert data["flags"][0].startswith("DUPLICATE_PHOTO: Same scale photo as REC-")
