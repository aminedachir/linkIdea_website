"""Route decorators for authenticated endpoints.

Both decorators validate the token (signature, expiry, type, blocklist), load the user from the
database (deleted users -> 401) and reject inactive accounts (403). The role-based decorator added
in a later step builds on these and reads `current_user.role` from the same DB-loaded user.
"""
from functools import wraps

from flask_jwt_extended import current_user, verify_jwt_in_request

from ..models import Role
from .errors import ApiError


def _authenticate(refresh: bool):
    verify_jwt_in_request(refresh=refresh)  # raises -> JSON 401 via jwt_callbacks
    if not current_user.is_active:
        raise ApiError("This account is inactive.", 403, "account_inactive")
    return current_user


def auth_required(fn):
    """Requires a valid, non-revoked ACCESS token belonging to an existing, active user."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        _authenticate(refresh=False)
        return fn(*args, **kwargs)

    return wrapper


def refresh_required(fn):
    """Requires a valid, non-revoked REFRESH token belonging to an existing, active user."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        _authenticate(refresh=True)
        return fn(*args, **kwargs)

    return wrapper


def role_required(*roles):
    """Requires a valid ACCESS token, an existing active user, and one of the given roles.

    The role is read from the database-loaded `current_user`, never from token claims or request data.
    401 = not authenticated, 403 `account_inactive` = deactivated, 403 `forbidden` = wrong role.
    Usage: @role_required("admin") or @role_required("investor", "owner").
    """
    if not roles or any(r not in Role.ALL for r in roles):
        raise ValueError(f"role_required needs one or more of {Role.ALL}, got {roles!r}")

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _authenticate(refresh=False)
            if user.role not in roles:
                raise ApiError("You do not have permission to perform this action.", 403, "forbidden")
            return fn(*args, **kwargs)

        return wrapper

    return decorator
