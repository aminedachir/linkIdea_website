from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Category, InvestorProfile, OwnerProfile, Role, User


def make_user(email="a@example.com", role=Role.INVESTOR, **kw):
    u = User(email=email, full_name=kw.pop("full_name", "Test User"), role=role, **kw)
    u.set_password("S3cure-passphrase!")
    return u


def commit(*objs):
    db.session.add_all(objs)
    db.session.commit()


def test_password_is_hashed_and_verifiable(app):
    u = make_user()
    assert u.password_hash != "S3cure-passphrase!"
    assert u.password_hash.startswith(("scrypt:", "pbkdf2:"))
    assert u.check_password("S3cure-passphrase!")
    assert not u.check_password("wrong")


def test_same_password_gets_different_hashes(app):
    a, b = make_user("a@example.com"), make_user("b@example.com")
    assert a.password_hash != b.password_hash


def test_user_defaults(app):
    u = make_user()
    commit(u)
    assert u.is_active is True
    assert u.created_at is not None and u.updated_at is not None


def test_normalize_email():
    assert User.normalize_email("  Foo@Example.COM ") == "foo@example.com"


def test_email_unique(app):
    commit(make_user("dup@example.com"))
    with pytest.raises(IntegrityError):
        commit(make_user("dup@example.com", role=Role.OWNER))
    db.session.rollback()


def test_email_must_be_lowercase(app):
    with pytest.raises(IntegrityError):
        commit(make_user("Upper@Example.com"))
    db.session.rollback()


def test_invalid_role_rejected(app):
    with pytest.raises(IntegrityError):
        commit(make_user(role="superuser"))
    db.session.rollback()


def test_required_fields(app):
    u = User(email="x@example.com", role=Role.OWNER)  # no name, no password
    with pytest.raises(IntegrityError):
        commit(u)
    db.session.rollback()


def test_investor_profile_relationship_and_sectors(app):
    tech = Category(slug="tech", name_ar="تقنية", name_fr="Technologie", name_en="Technology")
    agri = Category(slug="agri", name_ar="فلاحة", name_fr="Agriculture", name_en="Agriculture")
    u = make_user()
    u.investor_profile = InvestorProfile(title="Angel", budget_min=Decimal("1000"), budget_max=Decimal("50000"))
    u.investor_profile.sectors.extend([tech, agri])
    commit(u, tech, agri)

    assert u.investor_profile.user is u
    assert {c.slug for c in u.investor_profile.sectors} == {"tech", "agri"}
    assert tech.investors == [u.investor_profile]


def test_owner_profile_relationship(app):
    u = make_user("o@example.com", role=Role.OWNER)
    u.owner_profile = OwnerProfile(bio="Founder", location="Algiers")
    commit(u)
    assert db.session.get(OwnerProfile, u.id).user is u


def test_budget_constraints(app):
    u = make_user()
    u.investor_profile = InvestorProfile(budget_min=Decimal("500"), budget_max=Decimal("100"))
    with pytest.raises(IntegrityError):
        commit(u)
    db.session.rollback()

    u2 = make_user("n@example.com")
    u2.investor_profile = InvestorProfile(budget_min=Decimal("-1"))
    with pytest.raises(IntegrityError):
        commit(u2)
    db.session.rollback()


def test_deleting_user_cascades_to_profile_and_sector_links(app):
    cat = Category(slug="tech", name_ar="تقنية", name_fr="Technologie", name_en="Technology")
    u = make_user()
    u.investor_profile = InvestorProfile(title="Angel")
    u.investor_profile.sectors.append(cat)
    commit(u, cat)

    db.session.delete(u)
    db.session.commit()
    assert InvestorProfile.query.count() == 0
    assert db.session.execute(db.text("SELECT COUNT(*) FROM investor_sectors")).scalar() == 0
    assert Category.query.count() == 1  # categories survive


def test_category_slug_unique_and_localized_name(app):
    c = Category(slug="tech", name_ar="تقنية", name_fr="Technologie", name_en="Technology")
    commit(c)
    assert c.name_for("fr") == "Technologie"
    assert c.name_for("en") == "Technology"
    assert c.name_for("xx") == "تقنية"  # unknown language falls back to Arabic
    with pytest.raises(IntegrityError):
        commit(Category(slug="tech", name_ar="a", name_fr="b", name_en="c"))
    db.session.rollback()


def test_public_signup_roles_exclude_admin():
    assert Role.ADMIN not in Role.PUBLIC_SIGNUP
