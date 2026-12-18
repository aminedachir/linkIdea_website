from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import InvestorProfile, OwnerProfile, Role, User
from ..schemas.admin import SORT_FIELDS
from ..schemas.profile import USER_FIELDS
from ..utils.errors import ApiError

PG_MAX_INT = 2**31 - 1


def _phone_conflict() -> ApiError:
    return ApiError("Account already exists.", 409, "conflict",
                    {"phone": ["An account with this phone number already exists."]})


def update_own_profile(user: User, data: dict) -> User:
    """Apply validated changes to the user and the matching profile in ONE transaction."""
    if data.get("phone") and db.session.scalar(
        select(User.id).where(User.phone == data["phone"], User.id != user.id)
    ) is not None:
        raise _phone_conflict()

    profile = None
    if user.role == Role.INVESTOR:
        profile = user.investor_profile or InvestorProfile()
    elif user.role == Role.OWNER:
        profile = user.owner_profile or OwnerProfile()

    # budget range must hold for the merged result, not just for the submitted fields
    if user.role == Role.INVESTOR and ("budget_min" in data or "budget_max" in data):
        lo = data["budget_min"] if "budget_min" in data else profile.budget_min
        hi = data["budget_max"] if "budget_max" in data else profile.budget_max
        if lo is not None and hi is not None and Decimal(hi) < Decimal(lo):
            raise ApiError("Validation failed.", 422, "validation_error",
                           {"budget_max": ["budget_max must be greater than or equal to budget_min."]})

    try:
        for key, value in data.items():
            setattr(user if key in USER_FIELDS else profile, key, value)
        if profile is not None and profile.user_id is None:  # profile row was missing: create it
            if user.role == Role.INVESTOR:
                user.investor_profile = profile
            else:
                user.owner_profile = profile
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        if "phone" in str(getattr(exc, "orig", exc)).lower():  # race with another request
            raise _phone_conflict()
        raise
    except Exception:
        db.session.rollback()
        raise
    return user


def list_users(*, page: int, per_page: int, q: str | None, role: str | None, is_active: bool | None, sort: str):
    stmt = select(User)
    if q:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{escaped}%"
        stmt = stmt.where(
            User.email.ilike(like, escape="\\") | User.full_name.ilike(like, escape="\\")
            | User.phone.ilike(like, escape="\\")
        )
    if role:
        stmt = stmt.where(User.role == role)
    if is_active is not None:
        stmt = stmt.where(User.is_active.is_(is_active))

    total = db.session.scalar(select(db.func.count()).select_from(stmt.subquery()))
    column = getattr(User, SORT_FIELDS[sort.lstrip("-")])
    order = column.desc() if sort.startswith("-") else column.asc()
    stmt = (
        stmt.options(selectinload(User.investor_profile), selectinload(User.owner_profile))  # avoid N+1
        .order_by(order, User.id.desc() if sort.startswith("-") else User.id.asc())  # stable pages
        .limit(per_page).offset((page - 1) * per_page)
    )
    return list(db.session.scalars(stmt)), total


def get_user_or_404(user_id: int) -> User:
    user = db.session.get(User, user_id) if 1 <= user_id <= PG_MAX_INT else None  # avoid PG int overflow
    if user is None:
        raise ApiError("User not found.", 404, "not_found")
    return user


def set_user_active(actor: User, user_id: int, active: bool) -> User:
    """Activate/deactivate in one transaction. The target row is locked (FOR UPDATE on PostgreSQL)
    so two concurrent admin actions cannot both pass the state check."""
    if not active and actor.id == user_id:
        raise ApiError("You cannot deactivate your own account.", 403, "self_deactivation_forbidden")
    try:
        user = None
        if 1 <= user_id <= PG_MAX_INT:
            user = db.session.scalar(
                select(User).where(User.id == user_id).with_for_update().execution_options(populate_existing=True)
            )
        if user is None:
            raise ApiError("User not found.", 404, "not_found")
        if user.is_active == active:
            state = "active" if active else "inactive"
            raise ApiError(f"User is already {state}.", 409, "invalid_state")
        user.is_active = active
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return user
