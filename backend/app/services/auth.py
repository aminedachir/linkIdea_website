from datetime import datetime, timezone

from flask_jwt_extended import create_access_token, create_refresh_token
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models import TokenBlocklist, User
from ..utils.errors import ApiError

_dummy_hash: str | None = None


def _burn_password_check(password: str) -> None:
    """Unknown email: run a hash check anyway so response time does not reveal whether an
    email is registered."""
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = generate_password_hash("not-a-real-password")
    check_password_hash(_dummy_hash, password)


def authenticate(email: str, password: str) -> User:
    """Return the active user for valid credentials, else raise ApiError.

    Unknown email and wrong password give the identical 401. The inactive check comes after the
    password check, so account status is only revealed to someone who knows the password.
    """
    user = db.session.scalar(select(User).where(User.email == User.normalize_email(email)))
    if user is None:
        _burn_password_check(password)
        raise ApiError("Invalid email or password.", 401, "invalid_credentials")
    if not user.check_password(password):
        raise ApiError("Invalid email or password.", 401, "invalid_credentials")
    if not user.is_active:
        raise ApiError("This account is inactive.", 403, "account_inactive")
    return user


def issue_access_token(user: User) -> str:
    return create_access_token(identity=str(user.id))  # no role / is_active claims, by design


def issue_tokens(user: User) -> dict:
    return {
        "access_token": issue_access_token(user),
        "refresh_token": create_refresh_token(identity=str(user.id)),
        "token_type": "Bearer",
    }


def revoke_token(payload: dict) -> None:
    """Add the token's jti to the blocklist (one transaction). Idempotent: if the jti is already
    there (concurrent request) the unique constraint fires and we treat it as revoked."""
    entry = TokenBlocklist(
        jti=payload["jti"],
        token_type=payload["type"],
        user_id=int(payload["sub"]),
        expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
    )
    try:
        db.session.add(entry)
        db.session.commit()
    except IntegrityError:
        # Already revoked by a concurrent request, or the user was deleted in the meantime
        # (FK). Either way this token is unusable, so the outcome is the one the caller wants.
        db.session.rollback()
    except Exception:
        db.session.rollback()
        raise


def purge_expired_tokens(now: datetime | None = None) -> int:
    """Delete blocklist rows whose tokens have expired anyway. Not scheduled yet; intended for a
    CLI command or cron job. Returns the number of rows removed."""
    now = now or datetime.now(timezone.utc)
    try:
        result = db.session.execute(delete(TokenBlocklist).where(TokenBlocklist.expires_at < now))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return result.rowcount
