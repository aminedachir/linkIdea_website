"""Phase 3 Block 1: category seed command and the public categories endpoint."""
from app.extensions import db
from app.models import Category
from app.services.categories import CATEGORY_SEED, seed_categories
from tests.helpers import assert_error

CATEGORIES = "/api/v1/categories"


def run_seed(app):
    return app.test_cli_runner().invoke(args=["seed-categories"])


# ---------- seed command ----------

def test_seed_command_creates_all_categories(app):
    result = run_seed(app)
    assert result.exit_code == 0, result.output
    assert "6 created, 0 already present" in result.output
    assert Category.query.count() == len(CATEGORY_SEED) == 6


def test_seed_command_is_idempotent(app):
    run_seed(app)
    before = [(c.id, c.slug, c.name_ar, c.name_fr, c.name_en) for c in Category.query.order_by(Category.id)]
    for _ in range(3):
        result = run_seed(app)
        assert result.exit_code == 0, result.output
        assert "0 created, 6 already present" in result.output
    after = [(c.id, c.slug, c.name_ar, c.name_fr, c.name_en) for c in Category.query.order_by(Category.id)]
    assert after == before


def test_seed_has_three_languages_and_unique_slugs(app):
    run_seed(app)
    slugs = [c.slug for c in Category.query.all()]
    assert len(slugs) == len(set(slugs))
    for c in Category.query.all():
        assert c.name_ar and c.name_fr and c.name_en
    tech = Category.query.filter_by(slug="tech").one()
    assert (tech.name_ar, tech.name_fr, tech.name_en) == ("التكنولوجيا", "Technologie", "Technology")


def test_seed_does_not_overwrite_existing_names(app):
    db.session.add(Category(slug="tech", name_ar="تقنية", name_fr="Tech", name_en="Tech custom"))
    db.session.commit()
    created, skipped = seed_categories()
    assert (created, skipped) == (5, 1)
    tech = Category.query.filter_by(slug="tech").one()
    assert (tech.name_ar, tech.name_fr, tech.name_en) == ("تقنية", "Tech", "Tech custom")
    assert Category.query.count() == 6


def test_seed_keeps_extra_categories(app):
    db.session.add(Category(slug="custom", name_ar="خاص", name_fr="Spécial", name_en="Custom"))
    db.session.commit()
    run_seed(app)
    assert Category.query.filter_by(slug="custom").count() == 1
    assert Category.query.count() == 7


# ---------- GET /api/v1/categories ----------

def test_categories_empty(client):
    resp = client.get(CATEGORIES)
    assert resp.status_code == 200
    assert resp.get_json() == {"categories": []}


def test_categories_public_and_shape(app, client):
    run_seed(app)
    resp = client.get(CATEGORIES)  # no Authorization header
    assert resp.status_code == 200
    items = resp.get_json()["categories"]
    assert len(items) == 6
    for item in items:
        assert set(item) == {"id", "slug", "name_ar", "name_fr", "name_en"}
        assert isinstance(item["id"], int)
    assert [i["id"] for i in items] == sorted(i["id"] for i in items)
    assert {i["slug"] for i in items} == {s["slug"] for s in CATEGORY_SEED}


def test_categories_returns_arabic_utf8_intact(app, client):
    run_seed(app)
    items = client.get(CATEGORIES).get_json()["categories"]
    assert next(i for i in items if i["slug"] == "health")["name_ar"] == "الصحة"


def test_categories_ignores_invalid_token(app, client):
    run_seed(app)
    resp = client.get(CATEGORIES, headers={"Authorization": "Bearer not-a-token"})
    assert resp.status_code == 200


def test_categories_only_get_allowed(client):
    for method in ("post", "put", "patch", "delete"):
        resp = getattr(client, method)(CATEGORIES, json={})
        assert_error(resp, 405, "method_not_allowed")


def test_existing_health_endpoint_unaffected(client):
    assert client.get("/api/v1/health").get_json() == {"status": "ok"}
