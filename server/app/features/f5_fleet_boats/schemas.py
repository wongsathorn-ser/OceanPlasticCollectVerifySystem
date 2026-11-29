from datetime import date, datetime

from pydantic import BaseModel, Field


class BoatCreate(BaseModel):
    code: str
    name: str
    capacity_kg: float = Field(gt=0)
    active: bool = True


class BoatUpdate(BaseModel):
    code: str | None = None
    name: str | None = None
    capacity_kg: float | None = Field(default=None, gt=0)
    active: bool | None = None


class BoatOut(BaseModel):
    id: int
    code: str
    name: str
    capacity_kg: float
    active: bool
    records: int


class MaterialBreakdownItem(BaseModel):
    material: str
    verified_kg: float


class FleetBoatSummary(BaseModel):
    id: int
    code: str
    name: str
    verified_kg: float
    payout_thb: float = 0  # CHG-002: rewards for this boat's VERIFIED records in the period


class FleetSummaryOut(BaseModel):
    period: str
    verified_kg: float
    pending_kg: float
    records: int
    boats: int
    boats_by_verified: list[FleetBoatSummary]
    material_breakdown: list[MaterialBreakdownItem]
    pending_records: int
    total_payout_thb: float = 0  # CHG-002: sum of payout_thb over all boats


class RecentRecordOut(BaseModel):
    id: int
    record_number: str
    weight_kg: float
    material: str
    status: str
    recorded_at: str


class BoatPerformanceOut(BaseModel):
    id: int
    code: str
    name: str
    capacity_kg: float
    active: bool
    verified_kg: float
    records: int
    pending_kg: float
    crew: int
    material_breakdown: list[MaterialBreakdownItem]
    recent_records: list[RecentRecordOut]


# ---------- CHG-002 reward rates (admin) ----------

class RewardRateIn(BaseModel):
    """A new rate. It never edits an old one; it applies from valid_from onwards."""

    material: str  # one of MATERIALS (checked in the service)
    rate_thb_per_kg: float = Field(gt=0)
    valid_from: date  # Thailand date; today or later


class RewardRateOut(BaseModel):
    id: int
    material: str
    rate_thb_per_kg: float
    valid_from: date
    created_by: int | None
    created_at: datetime
    current: bool  # True = the rate paid for a load collected today


# ---------- CHG-004 landing sites (admin) ----------

class LandingSiteIn(BaseModel):
    """A pier or port where crews may record collections (records must be within 100 m)."""

    name: str = Field(min_length=1, max_length=120)
    kind: str  # PIER | PORT (checked in the service)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    active: bool = True


class LandingSiteUpdate(BaseModel):
    """Change any field; leave the others out. active=False hides the site from the 100 m check."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    kind: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    active: bool | None = None


class LandingSiteOut(BaseModel):
    id: int
    name: str
    kind: str
    latitude: float
    longitude: float
    active: bool
    records: int  # records linked to this site (kept even when the site is turned off)
