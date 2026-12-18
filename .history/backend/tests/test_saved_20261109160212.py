"""Pass 1: investor save/unsave projects."""
import pytest

from app.extensions import db
from app.models import Category, Project, ProjectStatus, Role, SavedProject
from helpers import assert_error, auth_headers, make_user


@pytest.fixture()
def cat(app):
    c = Category(slug="tech", name_ar="ت", name_fr="Tech", name_en="Tech")
    db.session.add(c)
    db.session.commit()
    return c


@pytest.fixture()
def owner(app):
    return make_user("own@example.com", Role.OWNER, full_name="Own Er")


@pytest.fixture()
def investor(app):
    return make_user("inv@example.com", Role.INVESTOR, full_name="Inv Estor")


@pytest.fixture()
def approved_project(owner, cat):
    p = Project(owner_id=owner.id, category_id=cat.id, title="T", summary="S short short",
                description="D " * 20, stage="mvp", amount_required="1000",
                status=ProjectStatus.APPROVED)
    db.session.add(p)
    db.session.commit()
    return p


@pytest.fixture()
def pending_project(owner, cat):
    p = Project(owner_id=owner.id, category_id=cat.id, title="P", summary="S short short",
                description="D " * 20, stage="mvp", amount_required="1000",
                status=ProjectStatus.PENDING)
    db.session.add(p)
    db.session.commit()
    return p


def _h(client, email):
    return auth_headers(client, email)


class TestSave:
    def test_save_approved(self, client, investor, approved_project):
        r = client.post(f"/api/v1/projects/{approved_project.id}/save", headers=_h(client, "inv@example.com"))
        assert r.status_code == 200 and r.get_json()["saved"] is True
        assert db.session.get(SavedProject, (investor.id, approved_project.id)) is not None

    def test_save_is_idempotent(self, client, investor, approved_project):
        client.post(f"/api/v1/projects/{approved_project.id}/save", headers=_h(client, "inv@example.com"))
        r = client.post(f"/api/v1/projects/{approved_project.id}/save", headers=_h(client, "inv@example.com"))
        assert r.status_code == 200
        assert db.session.query(SavedProject).count() == 1

    def test_save_non_approved_404(self, client, investor, pending_project):
        r = client.post(f"/api/v1/projects/{pending_project.id}/save", headers=_h(client, "inv@example.com"))
        assert_error(r, 404, "not_found")

    def test_owner_forbidden(self, client, owner, approved_project):
        r = client.post(f"/api/v1/projects/{approved_project.id}/save", headers=_h(client, "own@example.com"))
        assert_error(r, 403, "forbidden")

    def test_unsave(self, client, investor, approved_project):
        client.post(f"/api/v1/projects/{approved_project.id}/save", headers=_h(client, "inv@example.com"))
        r = client.delete(f"/api/v1/projects/{approved_project.id}/save", headers=_h(client, "inv@example.com"))
        assert r.status_code == 200 and r.get_json()["saved"] is False
        assert db.session.get(SavedProject, (investor.id, approved_project.id)) is None

    def test_unsave_not_saved_404(self, client, investor, approved_project):
        r = client.delete(f"/api/v1/projects/{approved_project.id}/save", headers=_h(client, "inv@example.com"))
        assert_error(r, 404, "not_found")


class TestListSaved:
    def test_empty(self, client, investor):
        r = client.get("/api/v1/saved", headers=_h(client, "inv@example.com"))
        assert r.status_code == 200
        assert r.get_json()["projects"] == []
        assert r.get_json()["pagination"]["total"] == 0

    def test_lists_in_desc_order(self, client, investor, owner, cat):
        ids = []
        for i in range(3):
            p = Project(owner_id=owner.id, category_id=cat.id, title=f"P{i}", summary="S " * 3,
                        description="D " * 20, stage="mvp", amount_required="1000",
                        status=ProjectStatus.APPROVED)
            db.session.add(p)
            db.session.commit()
            client.post(f"/api/v1/projects/{p.id}/save", headers=_h(client, "inv@example.com"))
            ids.append(p.id)
        r = client.get("/api/v1/saved", headers=_h(client, "inv@example.com"))
        got = [p["id"] for p in r.get_json()["projects"]]
        assert got == list(reversed(ids))

    def test_owner_forbidden(self, client, owner):
        assert_error(client.get("/api/v1/saved", headers=_h(client, "own@example.com")),
                     403, "forbidden")