"""Phase 3 Block 1: Project, SavedProject and ContactRequest models and their constraints."""
from decimal import Decimal

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (
    Category, ContactRequest, ContactRequestStatus, Project, ProjectStage, ProjectStatus, Role, SavedProject, User,
)
from tests.helpers import make_user


@pytest.fixture()
def category(app):
    c = Category(slug="tech", name_ar="التكنولوجيا", name_fr="Technologie", name_en="Technology")
    db.session.add(c)
    db.session.commit()
    return c


@pytest.fixture()
def owner(app):
    return make_user("owner@example.com", role=Role.OWNER)


@pytest.fixture()
def investor(app):
    return make_user("investor@example.com", role=Role.INVESTOR)


def build_project(owner, category, **overrides):
    data = dict(
        owner_id=owner.id, category_id=category.id, title="Smart irrigation", summary="Saves water.",
        description="A longer description.", stage="mvp", amount_required=Decimal("5000000.00"),
    )
    data.update(overrides)
    return Project(**data)


def commit(*objs):
    db.session.add_all(objs)
    db.session.commit()


def assert_rejected(*objs):
    with pytest.raises(IntegrityError):
        commit(*objs)
    db.session.rollback()


# ---------- Project ----------

def test_project_defaults(owner, category):
    p = build_project(owner, category)
    commit(p)
    assert p.id is not None
    assert p.status == ProjectStatus.PENDING
    assert p.created_at is not None
    assert p.expected_value is None and p.location is None
    assert p.business_model is None and p.rejection_reason is None
    assert p.owner.id == owner.id and p.category.slug == "tech"


def test_project_optional_fields_roundtrip(owner, category):
    p = build_project(
        owner, category, expected_value=Decimal("12000000"), location="Setif",
        business_model="Subscription", status="rejected", rejection_reason="Incomplete",
    )
    commit(p)
    db.session.refresh(p)
    assert p.expected_value == Decimal("12000000.00")
    assert (p.location, p.business_model, p.rejection_reason) == ("Setif", "Subscription", "Incomplete")


@pytest.mark.parametrize("status", ProjectStatus.ALL)
def test_project_valid_statuses(owner, category, status):
    commit(build_project(owner, category, status=status))


@pytest.mark.parametrize("status", ["draft", "APPROVED", ""])
def test_project_invalid_status_rejected(owner, category, status):
    assert_rejected(build_project(owner, category, status=status))


@pytest.mark.parametrize("stage", ProjectStage.ALL)
def test_project_valid_stages(owner, category, stage):
    commit(build_project(owner, category, stage=stage))


@pytest.mark.parametrize("stage", ["scale", "MVP", ""])
def test_project_invalid_stage_rejected(owner, category, stage):
    assert_rejected(build_project(owner, category, stage=stage))


def test_project_amount_zero_allowed(owner, category):
    commit(build_project(owner, category, amount_required=Decimal("0")))


def test_project_negative_amount_rejected(owner, category):
    assert_rejected(build_project(owner, category, amount_required=Decimal("-0.01")))


@pytest.mark.parametrize("field", ["title", "summary", "description", "stage", "amount_required"])
def test_project_required_fields(owner, category, field):
    assert_rejected(build_project(owner, category, **{field: None}))


def test_project_requires_existing_owner_and_category(owner, category):
    assert_rejected(build_project(owner, category, owner_id=9999))
    assert_rejected(build_project(owner, category, category_id=9999))


def test_deleting_owner_deletes_projects(owner, category):
    p = build_project(owner, category)
    commit(p)
    project_id = p.id
    db.session.delete(db.session.get(User, owner.id))
    db.session.commit()
    assert db.session.get(Project, project_id) is None


def test_category_with_projects_cannot_be_deleted(owner, category):
    commit(build_project(owner, category))
    db.session.delete(category)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_project_indexes_and_constraints_declared(app):
    insp = inspect(db.engine)
    indexes = {i["name"]: i["column_names"] for i in insp.get_indexes("projects")}
    assert indexes["ix_projects_status_created_at"] == ["status", "created_at"]
    assert indexes["ix_projects_category_id"] == ["category_id"]
    assert indexes["ix_projects_owner_id"] == ["owner_id"]
    checks = {c["name"] for c in insp.get_check_constraints("projects")}
    assert {"ck_projects_amount_required_nonneg", "ck_projects_status", "ck_projects_stage"} <= checks


# ---------- SavedProject ----------

@pytest.fixture()
def project(owner, category):
    p = build_project(owner, category)
    commit(p)
    return p


def test_saved_project_roundtrip(investor, project):
    s = SavedProject(user_id=investor.id, project_id=project.id)
    commit(s)
    assert s.created_at is not None
    assert db.session.get(SavedProject, (investor.id, project.id)) is s


def test_saved_project_composite_primary_key(app):
    cols = [c.name for c in SavedProject.__table__.primary_key.columns]
    assert cols == ["user_id", "project_id"]


def test_saved_project_duplicate_rejected(investor, project):
    commit(SavedProject(user_id=investor.id, project_id=project.id))
    assert_rejected(SavedProject(user_id=investor.id, project_id=project.id))


def test_same_project_can_be_saved_by_different_users(investor, owner, project):
    commit(SavedProject(user_id=investor.id, project_id=project.id), SavedProject(user_id=owner.id, project_id=project.id))
    assert SavedProject.query.count() == 2


def test_saved_project_requires_existing_rows(investor, project):
    assert_rejected(SavedProject(user_id=9999, project_id=project.id))
    assert_rejected(SavedProject(user_id=investor.id, project_id=9999))


def test_deleting_project_removes_saved_rows(investor, project):
    commit(SavedProject(user_id=investor.id, project_id=project.id))
    db.session.delete(project)
    db.session.commit()
    assert SavedProject.query.count() == 0


def test_deleting_user_removes_saved_rows(investor, project):
    commit(SavedProject(user_id=investor.id, project_id=project.id))
    db.session.delete(db.session.get(User, investor.id))
    db.session.commit()
    assert SavedProject.query.count() == 0
    assert db.session.get(Project, project.id) is not None


# ---------- ContactRequest ----------

def make_request(sender, recipient, project=None, **kw):
    return ContactRequest(
        sender_id=sender.id, recipient_id=recipient.id, project_id=project.id if project else None,
        message=kw.pop("message", "I am interested in your project."), **kw,
    )


def test_contact_request_defaults(investor, owner, project):
    r = make_request(investor, owner, project)
    commit(r)
    assert r.id is not None and r.status == ContactRequestStatus.PENDING and r.created_at is not None
    assert r.sender.id == investor.id and r.recipient.id == owner.id and r.project.id == project.id


def test_contact_request_project_is_optional(investor, owner):
    r = make_request(investor, owner)
    commit(r)
    assert r.project_id is None


@pytest.mark.parametrize("status", ContactRequestStatus.ALL)
def test_contact_request_valid_statuses(investor, owner, status):
    commit(make_request(investor, owner, status=status))


def test_contact_request_invalid_status_rejected(investor, owner):
    assert_rejected(make_request(investor, owner, status="archived"))


def test_contact_request_cannot_target_self(investor):
    assert_rejected(make_request(investor, investor))


@pytest.mark.parametrize("message", [None, "", "   "])
def test_contact_request_message_required_and_not_blank(investor, owner, message):
    assert_rejected(make_request(investor, owner, message=message))


def test_contact_request_requires_existing_users(investor, owner):
    assert_rejected(ContactRequest(sender_id=9999, recipient_id=owner.id, message="hi"))
    assert_rejected(ContactRequest(sender_id=investor.id, recipient_id=9999, message="hi"))
    assert_rejected(make_request(investor, owner).__class__(
        sender_id=investor.id, recipient_id=owner.id, project_id=9999, message="hi"))


def test_multiple_requests_between_same_users_allowed(investor, owner, project):
    commit(make_request(investor, owner, project), make_request(investor, owner, project))
    assert ContactRequest.query.count() == 2


def test_deleting_project_keeps_request_with_null_project(investor, owner, project):
    r = make_request(investor, owner, project)
    commit(r)
    db.session.delete(project)
    db.session.commit()
    db.session.refresh(r)
    assert r.project_id is None


def test_deleting_either_user_removes_request(investor, owner):
    commit(make_request(investor, owner))
    db.session.delete(db.session.get(User, owner.id))
    db.session.commit()
    assert ContactRequest.query.count() == 0


def test_contact_request_indexes_declared(app):
    insp = inspect(db.engine)
    indexes = {i["name"]: i["column_names"] for i in insp.get_indexes("contact_requests")}
    assert indexes["ix_contact_requests_sender_id"] == ["sender_id"]
    assert indexes["ix_contact_requests_project_id"] == ["project_id"]
    assert indexes["ix_contact_requests_recipient_status"] == ["recipient_id", "status"]
