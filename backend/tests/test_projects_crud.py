"""Pass 1: owner project CRUD + admin moderation."""
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Category, Project, ProjectStage, ProjectStatus, Role
from helpers import assert_error, auth_headers, make_user

PROJECTS = "/api/v1/projects"
ADMIN_PROJECTS = "/api/v1/admin/projects"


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
def admin(app):
    return make_user("adm@example.com", Role.ADMIN, full_name="Ad Min")


@pytest.fixture()
def investor(app):
    return make_user("inv@example.com", Role.INVESTOR, full_name="Inv Estor")


def _body(cat, **over):
    data = {
        "title": "Smart irrigation",
        "summary": "Saves water in arid regions.",
        "description": "A longer description that exceeds twenty chars.",
        "stage": "mvp",
        "amount_required": "500000.00",
        "category_id": cat.id,
    }
    data.update(over)
    return data


def _h(client, email):
    return auth_headers(client, email)


# ------------------------------------------------------------------ create

class TestCreateProject:
    def test_owner_creates_pending(self, client, owner, cat):
        r = client.post(PROJECTS, json=_body(cat), headers=_h(client, "own@example.com"))
        assert r.status_code == 201, r.get_json()
        p = r.get_json()["project"]
        assert p["status"] == "pending" and p["rejection_reason"] is None
        assert p["amount_required"] == "500000.00"
        assert p["category"]["slug"] == "tech"
        assert Project.query.count() == 1

    def test_investor_forbidden(self, client, investor, cat):
        r = client.post(PROJECTS, json=_body(cat), headers=_h(client, "inv@example.com"))
        assert_error(r, 403, "forbidden")

    def test_admin_forbidden(self, client, admin, cat):
        r = client.post(PROJECTS, json=_body(cat), headers=_h(client, "adm@example.com"))
        assert_error(r, 403, "forbidden")

    def test_unauthenticated(self, client, cat):
        assert_error(client.post(PROJECTS, json=_body(cat)), 401, "authorization_required")

    def test_status_cannot_be_set_by_client(self, client, owner, cat):
        r = client.post(PROJECTS, json=_body(cat, status="approved"), headers=_h(client, "own@example.com"))
        assert_error(r, 422, "validation_error")
        assert "status" in r.get_json()["error"]["details"]

    def test_unknown_category(self, client, owner, cat):
        r = client.post(PROJECTS, json=_body(cat, category_id=9999), headers=_h(client, "own@example.com"))
        assert_error(r, 422, "validation_error")
        assert "category_id" in r.get_json()["error"]["details"]

    @pytest.mark.parametrize("field,value", [
        ("title", "ab"), ("title", "x" * 201),
        ("summary", "short"), ("description", "short"),
        ("stage", "scale"), ("amount_required", "-1"), ("amount_required", "abc"),
    ])
    def test_invalid_fields(self, client, owner, cat, field, value):
        r = client.post(PROJECTS, json=_body(cat, **{field: value}), headers=_h(client, "own@example.com"))
        assert_error(r, 422, "validation_error")
        assert field in r.get_json()["error"]["details"]


# ------------------------------------------------------------------ update

class TestUpdateProject:
    def _create(self, client, cat, **over):
        r = client.post(PROJECTS, json=_body(cat, **over), headers=_h(client, "own@example.com"))
        return r.get_json()["project"]["id"]

    def test_owner_updates_pending(self, client, owner, cat):
        pid = self._create(client, cat)
        r = client.patch(f"{PROJECTS}/{pid}", json={"title": "New title"}, headers=_h(client, "own@example.com"))
        assert r.status_code == 200
        assert r.get_json()["project"]["title"] == "New title"
        assert db.session.get(Project, pid).status == ProjectStatus.PENDING

    def test_other_owner_cannot_edit(self, client, owner, cat):
        make_user("other@example.com", Role.OWNER)
        pid = self._create(client, cat)
        r = client.patch(f"{PROJECTS}/{pid}", json={"title": "New"}, headers=_h(client, "other@example.com"))
        assert_error(r, 404, "not_found")

    def test_approved_is_read_only(self, client, owner, cat, admin):
        pid = self._create(client, cat)
        client.post(f"{ADMIN_PROJECTS}/{pid}/approve", headers=_h(client, "adm@example.com"))
        r = client.patch(f"{PROJECTS}/{pid}", json={"title": "New"}, headers=_h(client, "own@example.com"))
        assert_error(r, 409, "invalid_state")

    def test_rejected_edit_resets_to_pending(self, client, owner, cat, admin):
        pid = self._create(client, cat)
        client.post(f"{ADMIN_PROJECTS}/{pid}/reject", json={"reason": "Missing info"},
                    headers=_h(client, "adm@example.com"))
        r = client.patch(f"{PROJECTS}/{pid}", json={"description": "Corrected description longer than 20 chars."},
                         headers=_h(client, "own@example.com"))
        assert r.status_code == 200
        p = r.get_json()["project"]
        assert p["status"] == "pending" and p["rejection_reason"] is None

    def test_empty_body(self, client, owner, cat):
        pid = self._create(client, cat)
        r = client.patch(f"{PROJECTS}/{pid}", json={}, headers=_h(client, "own@example.com"))
        assert_error(r, 422, "validation_error")


# ------------------------------------------------------------------ delete

class TestDeleteProject:
    def _create(self, client, cat):
        r = client.post(PROJECTS, json=_body(cat), headers=_h(client, "own@example.com"))
        return r.get_json()["project"]["id"]

    def test_delete_pending(self, client, owner, cat):
        pid = self._create(client, cat)
        assert client.delete(f"{PROJECTS}/{pid}", headers=_h(client, "own@example.com")).status_code == 200
        assert db.session.get(Project, pid) is None

    def test_delete_approved_rejected_409(self, client, owner, cat, admin):
        pid = self._create(client, cat)
        client.post(f"{ADMIN_PROJECTS}/{pid}/approve", headers=_h(client, "adm@example.com"))
        assert_error(client.delete(f"{PROJECTS}/{pid}", headers=_h(client, "own@example.com")),
                     409, "invalid_state")


# ------------------------------------------------------------------ /mine

class TestMyProjects:
    def test_lists_only_own(self, client, owner, cat):
        make_user("other@example.com", Role.OWNER)
        client.post(PROJECTS, json=_body(cat, title="Mine"), headers=_h(client, "own@example.com"))
        client.post(PROJECTS, json=_body(cat, title="Other"), headers=_h(client, "other@example.com"))
        r = client.get(f"{PROJECTS}/mine", headers=_h(client, "own@example.com"))
        assert r.status_code == 200
        titles = [p["title"] for p in r.get_json()["projects"]]
        assert titles == ["Mine"]
        assert r.get_json()["pagination"]["total"] == 1

    def test_filter_by_status(self, client, owner, cat, admin):
        pid = client.post(PROJECTS, json=_body(cat, title="Approved one"),
                          headers=_h(client, "own@example.com")).get_json()["project"]["id"]
        client.post(PROJECTS, json=_body(cat, title="Pending one"),
                    headers=_h(client, "own@example.com"))
        client.post(f"{ADMIN_PROJECTS}/{pid}/approve", headers=_h(client, "adm@example.com"))
        r = client.get(f"{PROJECTS}/mine?status=approved", headers=_h(client, "own@example.com"))
        assert [p["title"] for p in r.get_json()["projects"]] == ["Approved one"]


# ------------------------------------------------------------------ admin moderation

class TestAdminModeration:
    def _create(self, client, owner, cat):
        return client.post(PROJECTS, json=_body(cat), headers=_h(client, "own@example.com")).get_json()["project"]["id"]

    def test_investor_forbidden(self, client, investor, owner, cat):
        pid = self._create(client, owner, cat)
        for url in (ADMIN_PROJECTS, f"{ADMIN_PROJECTS}/{pid}/approve", f"{ADMIN_PROJECTS}/{pid}/reject"):
            r = client.get(url, headers=_h(client, "inv@example.com")) if url == ADMIN_PROJECTS \
                else client.post(url, json={"reason": "x"}, headers=_h(client, "inv@example.com"))
            assert_error(r, 403, "forbidden")

    def test_approve_pending(self, client, admin, owner, cat):
        pid = self._create(client, owner, cat)
        r = client.post(f"{ADMIN_PROJECTS}/{pid}/approve", headers=_h(client, "adm@example.com"))
        assert r.status_code == 200 and r.get_json()["project"]["status"] == "approved"
        assert db.session.get(Project, pid).status == ProjectStatus.APPROVED

    def test_approve_already_approved_409(self, client, admin, owner, cat):
        pid = self._create(client, owner, cat)
        client.post(f"{ADMIN_PROJECTS}/{pid}/approve", headers=_h(client, "adm@example.com"))
        assert_error(client.post(f"{ADMIN_PROJECTS}/{pid}/approve", headers=_h(client, "adm@example.com")),
                     409, "invalid_state")

    def test_reject_requires_reason(self, client, admin, owner, cat):
        pid = self._create(client, owner, cat)
        r = client.post(f"{ADMIN_PROJECTS}/{pid}/reject", json={"reason": "  "}, headers=_h(client, "adm@example.com"))
        assert_error(r, 422, "validation_error")
        assert "rejection_reason" in r.get_json()["error"]["details"]

    def test_reject_sets_reason(self, client, admin, owner, cat):
        pid = self._create(client, owner, cat)
        r = client.post(f"{ADMIN_PROJECTS}/{pid}/reject", json={"reason": "Missing info"},
                        headers=_h(client, "adm@example.com"))
        assert r.status_code == 200
        p = r.get_json()["project"]
        assert p["status"] == "rejected" and p["rejection_reason"] == "Missing info"

    def test_list_filters(self, client, admin, owner, cat):
        pid = self._create(client, owner, cat)
        client.post(f"{ADMIN_PROJECTS}/{pid}/approve", headers=_h(client, "adm@example.com"))
        client.post(PROJECTS, json=_body(cat, title="Pending one"), headers=_h(client, "own@example.com"))
        body = client.get(f"{ADMIN_PROJECTS}?status=pending", headers=_h(client, "adm@example.com")).get_json()
        assert body["pagination"]["total"] == 1
        assert body["projects"][0]["status"] == "pending"

    def test_missing_project_404(self, client, admin):
        assert_error(client.post(f"{ADMIN_PROJECTS}/9999/approve", headers=_h(client, "adm@example.com")),
                     404, "not_found")