from sqlalchemy import CheckConstraint, Index, func
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db


class Role:
    INVESTOR = "investor"
    OWNER = "owner"
    ADMIN = "admin"
    ALL = (INVESTOR, OWNER, ADMIN)
    PUBLIC_SIGNUP = (INVESTOR, OWNER)  # admins are never created via public registration


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('investor', 'owner', 'admin')", name="ck_users_role"),
        CheckConstraint("email = lower(email)", name="ck_users_email_lowercase"),
        Index("ix_users_role_is_active", "role", "is_active"),
    )

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), nullable=False, unique=True)  # unique index; stored lowercase
    phone = db.Column(db.String(32), unique=True)  # stored normalized (+213...); NULLs may repeat
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    avatar_path = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    investor_profile = db.relationship(
        "InvestorProfile", back_populates="user", uselist=False, cascade="all, delete-orphan", passive_deletes=True
    )
    owner_profile = db.relationship(
        "OwnerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan", passive_deletes=True
    )

    @staticmethod
    def normalize_email(email: str) -> str:
        return email.strip().lower()

    def set_password(self, password: str) -> None:
        # Werkzeug default (scrypt, per-hash random salt)
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.id} {self.email} {self.role}>"
