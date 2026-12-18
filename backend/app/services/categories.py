"""Category seed data and an idempotent seeding routine.

Slugs match the keys of the frontend taxonomy (taxonomy.categories); the names are the
frontend's existing ar/fr/en translations, so seeded data and the UI agree.
"""
from ..extensions import db
from ..models import Category

CATEGORY_SEED = (
    {"slug": "tech", "name_ar": "التكنولوجيا", "name_fr": "Technologie", "name_en": "Technology"},
    {"slug": "agri", "name_ar": "الفلاحة", "name_fr": "Agriculture", "name_en": "Agriculture"},
    {"slug": "health", "name_ar": "الصحة", "name_fr": "Santé", "name_en": "Health"},
    {"slug": "education", "name_ar": "التعليم", "name_fr": "Éducation", "name_en": "Education"},
    {"slug": "energy", "name_ar": "الطاقة", "name_fr": "Énergie", "name_en": "Energy"},
    {"slug": "commerce", "name_ar": "التجارة", "name_fr": "Commerce", "name_en": "Commerce"},
)


def seed_categories() -> tuple[int, int]:
    """Insert the categories that are missing (matched by slug). Existing rows are never
    modified, so names edited later are preserved. Returns (created, skipped)."""
    existing = {slug for (slug,) in db.session.query(Category.slug).all()}
    created = 0
    for item in CATEGORY_SEED:
        if item["slug"] in existing:
            continue
        db.session.add(Category(**item))
        created += 1
    db.session.commit()
    return created, len(CATEGORY_SEED) - created
