"""Feature 5 - Fleet & boats: API routes.

Fleet & boats API backed by PostgreSQL through SQLModel.

Who may call what (spec section 3, checked with F1's dependencies):
    GET   /boats                 any signed-in user (crews pick a boat in F2)
    POST  /boats, PATCH /boats   ADMIN
    GET   /fleet/*               SPONSOR_MANAGEMENT
    GET   /admin/reward-rates    ADMIN   CHG-002 list rates (current rate marked)
    POST  /admin/reward-rates    ADMIN   CHG-002 add a rate from a date (today or later)
    GET   /admin/landing-sites   ADMIN   CHG-004 list piers and ports
    POST  /admin/landing-sites   ADMIN   CHG-004 add a site
    PATCH /admin/landing-sites/{id}  ADMIN  CHG-004 edit / turn a site on or off

Owner: Natthachaimongkol Chayopathum
"""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.database import SessionDep
from app.features.f1_accounts.dependencies import CurrentUser, require_role

from .schemas import (
    BoatCreate,
    BoatOut,
    BoatUpdate,
    BoatPerformanceOut,
    FleetSummaryOut,
    RewardRateIn,
    RewardRateOut,
    LandingSiteIn,
    LandingSiteOut,
    LandingSiteUpdate,
)

from .service import (
    get_boats,
    create_boat,
    update_boat,
    get_fleet_summary,
    get_boat_performance,
    list_reward_rates,
    add_reward_rate,
    list_landing_sites,
    add_landing_site,
    update_landing_site,
)


router = APIRouter(
    prefix="/api",
    tags=["F5 - Fleet & boats"],
)


@router.get("/boats", response_model=list[BoatOut])
def list_boats(db: SessionDep, user: CurrentUser):  # CurrentUser -> 401 when not signed in
    """Return all boats."""
    return get_boats(db)


@router.post("/boats", response_model=BoatOut, status_code=201, dependencies=[Depends(require_role("ADMIN"))])
def add_boat(boat: BoatCreate, db: SessionDep):
    """Create a new boat."""
    created = create_boat(
        db,
        boat.model_dump(),
    )

    if created is None:
        raise HTTPException(
            status_code=409,
            detail="Boat code already exists.",
        )

    return created


@router.patch("/boats/{boat_id}", response_model=BoatOut, dependencies=[Depends(require_role("ADMIN"))])
def edit_boat(
    boat_id: int,
    boat: BoatUpdate,
    db: SessionDep,
):
    """Update an existing boat."""
    updated = update_boat(
        db,
        boat_id,
        boat.model_dump(exclude_unset=True),
    )

    if updated is None:
        raise HTTPException(
            status_code=404,
            detail="Boat not found.",
        )

    return updated


@router.get(
    "/fleet/summary",
    response_model=FleetSummaryOut,
    dependencies=[Depends(require_role("SPONSOR_MANAGEMENT"))],
)
def fleet_summary(
    db: SessionDep,
    period: str = Query(default="month"),
):
    """Return fleet summary for the selected period."""

    if period not in {"month", "year"}:
        raise HTTPException(
            status_code=400,
            detail="Period must be 'month' or 'year'.",
        )

    summary = get_fleet_summary(
        db,
        period,
    )

    if summary is None:
        raise HTTPException(
            status_code=404,
            detail="Fleet summary not found.",
        )

    return summary


@router.get(
    "/fleet/boats/{boat_id}",
    response_model=BoatPerformanceOut,
    dependencies=[Depends(require_role("SPONSOR_MANAGEMENT"))],
)
def fleet_boat(
    boat_id: int,
    db: SessionDep,
    period: str = Query(default="month"),
):
    """Return performance information for one boat."""

    if period not in {"month", "year"}:
        raise HTTPException(
            status_code=400,
            detail="Period must be 'month' or 'year'.",
        )

    performance = get_boat_performance(
        db,
        boat_id,
        period,
    )

    if performance is None:
        raise HTTPException(
            status_code=404,
            detail="Boat performance not found.",
        )

    return performance


# ---------- CHG-002 reward rates (admin) ----------

@router.get(
    "/admin/reward-rates",
    response_model=list[RewardRateOut],
    dependencies=[Depends(require_role("ADMIN"))],
)
def get_reward_rates(db: SessionDep):
    """All reward rates, newest first per material; `current` = valid today."""
    return list_reward_rates(db)


@router.post(
    "/admin/reward-rates",
    response_model=RewardRateOut,
    status_code=201,
    dependencies=[Depends(require_role("ADMIN"))],
)
def post_reward_rate(rate: RewardRateIn, admin: CurrentUser, db: SessionDep):
    """Add a new rate for one material, valid from a date (today or later)."""
    return add_reward_rate(db, rate, admin.id)


# ---------- CHG-004 landing sites (admin) ----------

@router.get(
    "/admin/landing-sites",
    response_model=list[LandingSiteOut],
    dependencies=[Depends(require_role("ADMIN"))],
)
def get_landing_sites(db: SessionDep):
    """All landing sites (active first) with the number of records made at each."""
    return list_landing_sites(db)


@router.post(
    "/admin/landing-sites",
    response_model=LandingSiteOut,
    status_code=201,
    dependencies=[Depends(require_role("ADMIN"))],
)
def post_landing_site(site: LandingSiteIn, db: SessionDep):
    """Register a new pier or port."""
    return add_landing_site(db, site)


@router.patch(
    "/admin/landing-sites/{site_id}",
    response_model=LandingSiteOut,
    dependencies=[Depends(require_role("ADMIN"))],
)
def patch_landing_site(site_id: int, changes: LandingSiteUpdate, db: SessionDep):
    """Edit a site or turn it off (inactive sites no longer count for the 100 m check)."""
    return update_landing_site(db, site_id, changes)

