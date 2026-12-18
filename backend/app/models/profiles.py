from sqlalchemy import CheckConstraint

from ..extensions import db
from .category import investor_sectors


class InvestorProfile(db.Model):
    __tablename__ = "investor_profiles"
    __table_args__ = (
        CheckConstraint("budget_min IS NULL OR budget_min >= 0", name="ck_investor_budget_min_nonneg"),
        CheckConstraint("budget_max IS NULL OR budget_max >= 0", name="ck_investor_budget_max_nonneg"),
        CheckConstraint(
            "budget_min IS NULL OR budget_max IS NULL OR budget_max >= budget_min",
            name="ck_investor_budget_range",
        ),
    )

    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    title = db.Column(db.String(150))
    bio = db.Column(db.Text)
    location = db.Column(db.String(150), index=True)
    budget_min = db.Column(db.Numeric(14, 2))
    budget_max = db.Column(db.Numeric(14, 2))
    background = db.Column(db.Text)

    user = db.relationship("User", back_populates="investor_profile")
    sectors = db.relationship("Category", secondary=investor_sectors, back_populates="investors")


class OwnerProfile(db.Model):
    __tablename__ = "owner_profiles"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    bio = db.Column(db.Text)
    location = db.Column(db.String(150), index=True)
    background = db.Column(db.Text)

    user = db.relationship("User", back_populates="owner_profile")
