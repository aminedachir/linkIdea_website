# app/services/investors.py
"""Public investor listing and detail.

Active investors only, in every code path. Detail returns 404 (never 403) for
inactive / non-investor / missing, so a caller cannot tell the cases apart."""
from sqlalchemy import exists, select
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import Category, InvestorProfile, Role, User, investor_sectors
from ..schemas.public import INVESTOR_SORTS
from ..utils.errors import ApiError

PG_MAX_INT = 2 ** 31 - 1


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _active_investors():
    """Base statement: active users whose role is investor, with profile loaded."""
    return (
        select(User)
        .join(InvestorProfile, InvestorProfile.user_id == User.id)
        .where(User.role == Role.INVESTOR, User.is_active.is_(True))
        .options(
            selectinload(User.investor_profile).selectinload(InvestorProfile.sectors),
        )
    )


def list_investors(*, page: int, per_page: int, q: str | None, sector: str | None,
                   location: str | None, budget_min, budget_max, sort: str):
    stmt = _active_investors()

    if q:
        like = f"%{_escape_like(q)}%"
        stmt = stmt.where(
            User.full_name.ilike(like, escape="\\")
            | InvestorProfile.title.ilike(like, escape="\\")
            | InvestorProfile.bio.ilike(like, escape="\\")
        )
    if sector:
        stmt = stmt.where(
            exists().where(
                investor_sectors.c.investor_id == User.id,
                investor_sectors.c.category_id == Category.id,
                Category.slug == sector,
            )
        )
    if location:
        stmt = stmt.where(InvestorProfile.location.ilike(f"%{_escape_like(location)}%", escape="\\"))

    # Budget RANGE OVERLAP: investor range [inv_min, inv_max] intersects requested [req_min, req_max].
    # NULL bounds on either side mean "unbounded".
    if budget_min is not None:
        stmt = stmt.where(
            InvestorProfile.budget_max.is_(None) | (InvestorProfile.budget_max >= budget_min)
        )
    if budget_max is not None:
        stmt = stmt.where(
            InvestorProfile.budget_min.is_(None) | (InvestorProfile.budget_min <= budget_max)
        )

    total = db.session.scalar(select(db.func.count()).select_from(stmt.subquery()))

    descending, column_name = INVESTOR_SORTS[sort]
    if column_name is None:
        column = User.created_at
    elif column_name == "budget_min":
        column = InvestorProfile.budget_min
    else:  # budget_max
        column = InvestorProfile.budget_max

    primary = column.desc() if descending else column.asc()
    tiebreak = User.id.desc() if descending else User.id.asc()
    stmt = stmt.order_by(primary, tiebreak).limit(per_page).offset((page - 1) * per_page)
    return list(db.session.scalars(stmt).unique()), total


def get_public_investor_or_404(user_id: int) -> User:
    if not (1 <= user_id <= PG_MAX_INT):
        raise ApiError("Investor not found.", 404, "not_found")
    stmt = (
        select(User)
        .join(InvestorProfile, InvestorProfile.user_id == User.id)
        .where(
            User.id == user_id,
            User.role == Role.INVESTOR,
            User.is_active.is_(True),
        )
        .options(selectinload(User.investor_profile).selectinload(InvestorProfile.sectors))
    )
    user = db.session.scalar(stmt)
    if user is None:
        raise ApiError("Investor not found.", 404, "not_found")
    return user