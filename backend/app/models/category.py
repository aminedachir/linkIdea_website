from ..extensions import db

# Preferred sectors of an investor (many-to-many). Deleting either side removes the link row.
investor_sectors = db.Table(
    "investor_sectors",
    db.Column("investor_id", db.Integer, db.ForeignKey("investor_profiles.user_id", ondelete="CASCADE"), primary_key=True),
    db.Column("category_id", db.Integer, db.ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True),
    db.Index("ix_investor_sectors_category_id", "category_id"),
)


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), nullable=False, unique=True)
    name_ar = db.Column(db.String(120), nullable=False)
    name_fr = db.Column(db.String(120), nullable=False)
    name_en = db.Column(db.String(120), nullable=False)

    investors = db.relationship("InvestorProfile", secondary=investor_sectors, back_populates="sectors")

    def name_for(self, lang: str) -> str:
        """Localized name; falls back to Arabic (the default language)."""
        return getattr(self, f"name_{lang}", None) or self.name_ar

    def __repr__(self):
        return f"<Category {self.slug}>"
