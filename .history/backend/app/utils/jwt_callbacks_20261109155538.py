"""Flask-JWT-Extended callbacks: blocklist check, DB-backed user loading, and JSON errors in the
project's uniform {"error": {"code", "message"}} shape.

Role and is_active are never read from token claims. Tokens carry only the user id (sub), type, jti
and expiry; everything else is read from the database on each protected request.
"""
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import TokenBlocklist, User
from .errors import error_response


def register_jwt_callbacks(jwt) -> None:
    @jwt.token_in_blocklist_loader
    def _is_revoked(_header, payload) -> bool:
        jti = payload.get("jti")
        if not jti:
            return True

        return db.session.scalar(
            select(TokenBlocklist.id).where(TokenBlocklist.jti == jti)
        ) is not None

    @jwt.user_lookup_loader
    def _load_user(_header, payload):
        """Fresh read on every request (populate_existing bypasses any cached instance).
        Both profile relationships are eager-loaded so user_to_dict() never triggers a lazy
        load inside the JWT lookup phase. Returning None (deleted user / malformed subject)
        makes the request fail with 401."""
        try:
            user_id = int(payload["sub"])
        except (KeyError, TypeError, ValueError):
            return None
        stmt = (
            select(User)
            .where(User.id == user_id)
            .options(selectinload(User.investor_profile), selectinload(User.owner_profile))
            .execution_options(populate_existing=True)
        )
        return db.session.scalar(stmt)

    @jwt.unauthorized_loader
    def _missing_token(_reason):
        return error_response("Authentication required.", 401, "authorization_required")

    @jwt.invalid_token_loader
    def _invalid_token(_reason):  # bad signature, malformed, or wrong token type; reason is not echoed
        return error_response("Invalid token.", 401, "invalid_token")

    @jwt.expired_token_loader
    def _expired_token(_header, _payload):
        return error_response("Token has expired.", 401, "token_expired")

    @jwt.revoked_token_loader
    def _revoked_token(_header, _payload):
        return error_response("Token has been revoked.", 401, "token_revoked")

    @jwt.user_lookup_error_loader
    def _user_missing(_header, _payload):
        return error_response("The account for this token no longer exists.", 401, "user_not_found")