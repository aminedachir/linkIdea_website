from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import InvestorProfile, OwnerProfile, Role, User
from ..utils.errors import ApiError

_DUPLICATE_MESSAGES = {
    "email": "An account with this email already exists.",
    "phone": "An account with this phone number already exists.",
}


def _find_conflicts(email: str, phone: str | None) -> dict:
    conflicts = {}
    if db.session.scalar(select(User.id).where(User.email == email)) is not None:
        conflicts["email"] = [_DUPLICATE_MESSAGES["email"]]
    if phone and db.session.scalar(select(User.id).where(User.phone == phone)) is not None:
        conflicts["phone"] = [_DUPLICATE_MESSAGES["phone"]]
    return conflicts


def _conflict_from_integrity_error(exc: IntegrityError) -> dict:
    """Race condition: two requests passed the pre-check; the DB unique constraint decides."""
    text = str(getattr(exc, "orig", exc)).lower()
    found = {f: [m] for f, m in _DUPLICATE_MESSAGES.items() if f in text}
    return found or {"email": [_DUPLICATE_MESSAGES["email"]]}


def register_user(role: str, data: dict) -> User:
    """Create a user and the matching profile in ONE transaction. Rolls back on any failure."""
    if role not in Role.PUBLIC_SIGNUP:
        raise ValueError(f"Role '{role}' cannot be registered publicly.")

    conflicts = _find_conflicts(data["email"], data.get("phone"))
    if conflicts:
        raise ApiError("Account already exists.", 409, "conflict", conflicts)

    user = User(email=data["email"], phone=data.get("phone"), full_name=data["full_name"], role=role)
    user.set_password(data["password"])
    if role == Role.INVESTOR:
        user.investor_profile = InvestorProfile(
            title=data.get("title"), location=data.get("location"),
            budget_min=data.get("budget_min"), budget_max=data.get("budget_max"),
        )
    else:
        user.owner_profile = OwnerProfile(location=data.get("location"))

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError("Account already exists.", 409, "conflict", _conflict_from_integrity_error(exc))
    except Exception:
        db.session.rollback()
        raise
    return user
