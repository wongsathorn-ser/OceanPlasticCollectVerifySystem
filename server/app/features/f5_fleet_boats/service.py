"""Feature 5 - Fleet & boats service.

Fleet and boat data is stored in PostgreSQL through SQLModel.

Owner: Natthachaimongkol Chayopathum
"""

from fastapi import HTTPException
from sqlmodel import Session, select

from app.core.clock import thailand_month_start, thailand_year_start, to_thailand, utc_now
from app.core.rewards import boat_payouts
from app.features.f2_record_collection.models import MATERIALS, Record
from app.features.f5_fleet_boats.models import Boat, LandingSite, RewardRate


def _period_start(period: str):
    """Return the UTC start datetime for the selected Thailand period."""
    if period == "month":
        return thailand_month_start()

    if period == "year":
        return thailand_year_start()

    return None


def get_boats(db: Session):
    """Return all boats with their number of records."""

    boats = db.exec(
        select(Boat).order_by(Boat.code)
    ).all()

    result = []

    for boat in boats:
        record_count = len(
            db.exec(
                select(Record).where(Record.boat_id == boat.id)
            ).all()
        )

        result.append(
            {
                "id": boat.id,
                "code": boat.code,
                "name": boat.name,
                "capacity_kg": boat.capacity_kg,
                "active": boat.active,
                "records": record_count,
            }
        )

    return result


def create_boat(db: Session, boat_data):
    """Create a new boat in PostgreSQL."""

    existing = db.exec(
        select(Boat).where(Boat.code == boat_data["code"])
    ).first()

    if existing is not None:
        return None

    boat = Boat(
        code=boat_data["code"].strip(),
        name=boat_data["name"].strip(),
        capacity_kg=boat_data["capacity_kg"],
        active=boat_data.get("active", True),
    )

    db.add(boat)
    db.commit()
    db.refresh(boat)

    return {
        "id": boat.id,
        "code": boat.code,
        "name": boat.name,
        "capacity_kg": boat.capacity_kg,
        "active": boat.active,
        "records": 0,
    }


def update_boat(db: Session, boat_id: int, boat_data):
    """Update an existing boat in PostgreSQL."""

    boat = db.get(Boat, boat_id)

    if boat is None:
        return None

    if "code" in boat_data and boat_data["code"] is not None:
        boat.code = boat_data["code"].strip()

    if "name" in boat_data and boat_data["name"] is not None:
        boat.name = boat_data["name"].strip()

    if "capacity_kg" in boat_data and boat_data["capacity_kg"] is not None:
        boat.capacity_kg = boat_data["capacity_kg"]

    if "active" in boat_data and boat_data["active"] is not None:
        boat.active = boat_data["active"]

    db.add(boat)
    db.commit()
    db.refresh(boat)

    record_count = len(
        db.exec(
            select(Record).where(Record.boat_id == boat.id)
        ).all()
    )

    return {
        "id": boat.id,
        "code": boat.code,
        "name": boat.name,
        "capacity_kg": boat.capacity_kg,
        "active": boat.active,
        "records": record_count,
    }


def get_fleet_summary(db: Session, period: str = "month"):
    """Return fleet summary calculated from PostgreSQL records."""

    start = _period_start(period)

    if start is None:
        return None

    boats = db.exec(
        select(Boat).order_by(Boat.code)
    ).all()

    records = db.exec(
        select(Record).where(Record.recorded_at >= start)
    ).all()

    verified_records = [
        record
        for record in records
        if record.status == "VERIFIED"
    ]

    pending_records = [
        record
        for record in records
        if record.status == "PENDING"
    ]

    verified_kg = sum(
        record.weight_kg
        for record in verified_records
    )

    pending_kg = sum(
        record.weight_kg
        for record in pending_records
    )

    # CHG-002: payout per boat = rate valid on each record's collection date x weight,
    # VERIFIED records only (app/core/rewards.py), for the same period as the totals
    payouts = boat_payouts(db, since=start)

    boats_by_verified = []

    for boat in boats:
        boat_verified_kg = sum(
            record.weight_kg
            for record in verified_records
            if record.boat_id == boat.id
        )

        boats_by_verified.append(
            {
                "id": boat.id,
                "code": boat.code,
                "name": boat.name,
                "verified_kg": boat_verified_kg,
                "payout_thb": payouts.get(boat.id, 0.0),
            }
        )

    boats_by_verified.sort(
        key=lambda item: item["verified_kg"],
        reverse=True,
    )

    material_totals = {}

    for record in verified_records:
        material_totals[record.material] = (
            material_totals.get(record.material, 0)
            + record.weight_kg
        )

    material_breakdown = [
        {
            "material": material,
            "verified_kg": weight,
        }
        for material, weight in material_totals.items()
    ]

    material_breakdown.sort(
        key=lambda item: item["verified_kg"],
        reverse=True,
    )

    return {
        "period": period,
        "verified_kg": verified_kg,
        "pending_kg": pending_kg,
        "records": len(records),
        "boats": len(boats),
        "pending_records": len(pending_records),
        "boats_by_verified": boats_by_verified,
        "material_breakdown": material_breakdown,
        "total_payout_thb": round(sum(payouts.values()), 2),
    }


def get_boat_performance(
    db: Session,
    boat_id: int,
    period: str = "month",
):
    """Return performance information for one boat."""

    start = _period_start(period)

    if start is None:
        return None

    boat = db.get(Boat, boat_id)

    if boat is None:
        return None

    records = db.exec(
        select(Record)
        .where(
            Record.boat_id == boat_id,
            Record.recorded_at >= start,
        )
        .order_by(Record.recorded_at.desc())
    ).all()

    verified_records = [
        record
        for record in records
        if record.status == "VERIFIED"
    ]

    pending_records = [
        record
        for record in records
        if record.status == "PENDING"
    ]

    verified_kg = sum(
        record.weight_kg
        for record in verified_records
    )

    pending_kg = sum(
        record.weight_kg
        for record in pending_records
    )

    crew_ids = {
        record.crew_id
        for record in records
    }

    material_totals = {}

    for record in verified_records:
        material_totals[record.material] = (
            material_totals.get(record.material, 0)
            + record.weight_kg
        )

    material_breakdown = [
        {
            "material": material,
            "verified_kg": weight,
        }
        for material, weight in material_totals.items()
    ]

    material_breakdown.sort(
        key=lambda item: item["verified_kg"],
        reverse=True,
    )

    recent_records = []

    for record in records[:10]:
        recent_records.append(
            {
                "id": record.id,
                "record_number": record.record_number,
                "weight_kg": record.weight_kg,
                "material": record.material,
                "status": record.status,
                "recorded_at": record.recorded_at.isoformat(),
            }
        )

    return {
        "id": boat.id,
        "code": boat.code,
        "name": boat.name,
        "capacity_kg": boat.capacity_kg,
        "active": boat.active,
        "verified_kg": verified_kg,
        "records": len(records),
        "pending_kg": pending_kg,
        "crew": len(crew_ids),
        "material_breakdown": material_breakdown,
        "recent_records": recent_records,
    }


# ---------- CHG-002 reward rates (admin) ----------

def list_reward_rates(db: Session) -> list[dict]:
    """All rates, newest first per material. `current` marks the rate valid today (Thailand)."""
    today = to_thailand(utc_now()).date()
    rates = db.exec(select(RewardRate).order_by(RewardRate.material, RewardRate.valid_from.desc())).all()
    current_ids = set()
    for material in MATERIALS:
        valid = [r for r in rates if r.material == material and r.valid_from <= today]
        if valid:
            current_ids.add(max(valid, key=lambda r: r.valid_from).id)
    return [{**rate.model_dump(), "current": rate.id in current_ids} for rate in rates]


def add_reward_rate(db: Session, rate_in, admin_id: int) -> dict:
    """Add a new rate. Rules:
    - material must be one of MATERIALS, rate > 0 (schema)
    - valid_from must be today or later: a past date would change rewards
      that crews have already seen for verified records
    - only one rate per material and date (409)
    """
    if rate_in.material not in MATERIALS:
        raise HTTPException(status_code=400, detail="Choose a valid material.")
    today = to_thailand(utc_now()).date()
    if rate_in.valid_from < today:
        raise HTTPException(status_code=400, detail="A new rate must start today or later.")
    existing = db.exec(
        select(RewardRate).where(RewardRate.material == rate_in.material, RewardRate.valid_from == rate_in.valid_from)
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="This material already has a rate starting on that date.")
    rate = RewardRate(
        material=rate_in.material,
        rate_thb_per_kg=rate_in.rate_thb_per_kg,
        valid_from=rate_in.valid_from,
        created_by=admin_id,
    )
    db.add(rate)
    db.commit()
    db.refresh(rate)
    return next(r for r in list_reward_rates(db) if r["id"] == rate.id)


# ---------- CHG-004 landing sites (admin) ----------

SITE_KINDS = ("PIER", "PORT")


def _site_out(db: Session, site: LandingSite) -> dict:
    records = db.exec(select(Record.id).where(Record.landing_site_id == site.id)).all()
    return {**site.model_dump(include={"id", "name", "kind", "latitude", "longitude", "active"}), "records": len(records)}


def _check_site(db: Session, name: str | None, kind: str | None, site_id: int | None = None) -> None:
    if kind is not None and kind not in SITE_KINDS:
        raise HTTPException(status_code=400, detail="Kind must be PIER or PORT.")
    if name is not None:
        same = db.exec(select(LandingSite).where(LandingSite.name == name.strip())).first()
        if same and same.id != site_id:
            raise HTTPException(status_code=409, detail="A landing site with this name already exists.")


def list_landing_sites(db: Session) -> list[dict]:
    """All sites, active first, then by name."""
    sites = db.exec(select(LandingSite).order_by(LandingSite.active.desc(), LandingSite.name)).all()
    return [_site_out(db, site) for site in sites]


def add_landing_site(db: Session, site_in) -> dict:
    _check_site(db, site_in.name, site_in.kind)
    site = LandingSite(**site_in.model_dump())
    site.name = site.name.strip()
    db.add(site)
    db.commit()
    db.refresh(site)
    return _site_out(db, site)


def update_landing_site(db: Session, site_id: int, changes) -> dict:
    """Edit or turn a site on/off. Sites are never deleted, so old records keep their site."""
    site = db.get(LandingSite, site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="Landing site not found.")
    data = changes.model_dump(exclude_unset=True)
    _check_site(db, data.get("name"), data.get("kind"), site_id)
    for key, value in data.items():
        setattr(site, key, value.strip() if key == "name" else value)
    db.add(site)
    db.commit()
    db.refresh(site)
    return _site_out(db, site)
