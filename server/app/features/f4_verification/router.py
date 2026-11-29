"""Feature 4 - Sponsor / Management verification endpoints.

Spec: FR-4.1 - FR-4.5, BR-1 and BR-4.
CHG-003: spot-check list, confirm, reject (blocks the boat's auto-verify for 30 days).
CHG-002/003: reverse a verified record with a reason (its reward is reversed too).
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import SessionDep
from app.features.f1_accounts.dependencies import CurrentUser, require_role
from app.features.f1_accounts.schemas import UserOut
from app.features.f4_verification import service
from app.features.f4_verification.schemas import RejectIn, VerificationRecordOut

router = APIRouter(prefix="/api", tags=["F4 - Verification"])
Supervisor = Annotated[UserOut, Depends(require_role("SPONSOR_MANAGEMENT"))]


@router.get("/verify/queue", response_model=list[VerificationRecordOut])
def verification_queue(_user: Supervisor, db: SessionDep):
    """FR-4.1: pending records in oldest-first order."""
    return service.get_queue(db)


@router.get("/verify/history", response_model=list[VerificationRecordOut])
def decision_history(_user: Supervisor, db: SessionDep):
    """FR-4.5: verified and rejected records, with reviewer and decision date."""
    return service.get_history(db)


@router.get("/verify/records/{record_id}", response_model=VerificationRecordOut)
def verification_record(record_id: int, _user: Supervisor, db: SessionDep):
    """FR-4.2: details and protected scale-photo URL for review."""
    return service.get_record(db, record_id)


@router.post("/records/{record_id}/verify", response_model=VerificationRecordOut)
def verify_record(record_id: int, user: CurrentUser, _role: Supervisor, db: SessionDep):
    """FR-4.4: mark a pending record verified exactly once."""
    return service.decide(db, record_id, user.id, "VERIFIED")


@router.post("/records/{record_id}/reject", response_model=VerificationRecordOut)
def reject_record(record_id: int, payload: RejectIn, user: CurrentUser, _role: Supervisor, db: SessionDep):
    """FR-4.3/BR-4: reject a pending record with a non-empty reason."""
    return service.decide(db, record_id, user.id, "REJECTED", payload.reason)


# ---------- CHG-003 spot-checks ----------

@router.get("/verify/spot-checks", response_model=list[VerificationRecordOut])
def spot_checks(_user: Supervisor, db: SessionDep):
    """CHG-003: auto-verified records waiting for a manual spot-check, oldest first."""
    return service.get_spot_checks(db)


@router.post("/records/{record_id}/spot-check/confirm", response_model=VerificationRecordOut)
def confirm_spot_check(record_id: int, user: CurrentUser, _role: Supervisor, db: SessionDep):
    """CHG-003: the spot-check agrees; the record stays verified."""
    return service.confirm_spot(db, record_id, user.id)


@router.post("/records/{record_id}/spot-check/reject", response_model=VerificationRecordOut)
def reject_spot_check(record_id: int, payload: RejectIn, user: CurrentUser, _role: Supervisor, db: SessionDep):
    """CHG-003: the spot-check disagrees; the record is reversed and the boat loses auto-verify for 30 days."""
    return service.reject_spot(db, record_id, user.id, payload.reason)


# ---------- CHG-002 / CHG-003 reversal ----------

@router.post("/records/{record_id}/reverse", response_model=VerificationRecordOut)
def reverse_record(record_id: int, payload: RejectIn, user: CurrentUser, _role: Supervisor, db: SessionDep):
    """Reverse a VERIFIED record with a reason; its reward is reversed too (409 if not verified)."""
    return service.reverse(db, record_id, user.id, payload.reason)

