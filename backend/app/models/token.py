from sqlalchemy import func

from ..extensions import db


class TokenBlocklist(db.Model):
    """Revoked JWTs, identified by their jti. A row is only needed until the token's own
    expiry; expired rows are harmless and can be purged (see services.auth.purge_expired_tokens)."""

    __tablename__ = "token_blocklist"

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(36), nullable=False, unique=True)  # unique constraint = lookup index
    token_type = db.Column(db.String(10), nullable=False)  # "access" | "refresh"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    revoked_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())

    def __repr__(self):
        return f"<TokenBlocklist {self.jti} {self.token_type} user={self.user_id}>"
