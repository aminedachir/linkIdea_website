"""Pass 1: contact requests."""
import pytest

from app.extensions import db
from app.models import Category, ContactRequest, Project, ProjectStatus, Role
from helpers import assert_error, auth_headers, make_user


@pytest.fixture()
def owner(app):
    return make_user("own@example.com", Role.OWNER, full_name="Own Er")


@pytest.fixture()
def other_owner(app):
    return make_user("own2@example.com", Role.OWNER, full_name="Own Er2")


@pytest.fixture()
def investor(app):
    return make_user("inv@example.com", Role.INVESTOR, full_name="Inv Estor")


@pytest.fixture()
def cat(app):
    c = Category(slug="tech", name_ar="ت", name_fr="Tech", name_en="Tech")
    db.session.add(c)
    db.session.commit()
    return c


@pytest.fixture()
def project(owner, cat):
    p = Project(owner_id=owner.id, category_id=cat.id, title="T", summary="S " * 3,
                description="D " * 20, stage="mvp", amount_required="1000",
                status=ProjectStatus.APPROVED)
    db.session.add(p)
    db.session.commit()
    return p


def _h(client, email):
    return auth_headers(client, email)


class TestCreateContact:
    def test_investor_contacts_owner(self, client, investor, owner):
        r = client.post("/api/v1/contacts",
                        json={"recipient_id": owner.id, "message": "I am interested."},
                        headers=_h(client, "inv@example.com"))
        assert r.status_code == 201
        assert r.get_json()["contact"]["status"] == "pending"
        assert ContactRequest.query.count() == 1

    def test_with_project(self, client, investor, owner, project):
        r = client.post("/api/v1/contacts",
                        json={"recipient_id": owner.id, "project_id": project.id, "message": "About your project."},
                        headers=_h(client, "inv@example.com"))
        assert r.status_code == 201
        assert r.get_json()["contact"]["project_id"] == project.id

    def test_cannot_contact_self(self, client, investor):
        r = client.post("/api/v1/contacts",
                        json={"recipient_id": investor.id, "message": "Hi"},
                        headers=_h(client, "inv@example.com"))
        assert_error(r, 422, "validation_error")
        assert "recipient_id" in r.get_json()["error"]["details"]

    def test_recipient_must_be_owner(self, client, investor):
        other_inv = make_user("inv2@example.com", Role.INVESTOR)
        r = client.post("/api/v1/contacts",
                        json={"recipient_id": other_inv.id, "message": "Hi"},
                        headers=_h(client, "inv@example.com"))
        assert_error(r, 422, "validation_error")

    def test_project_must_belong_to_recipient(self, client, investor, owner, other_owner, cat):
        foreign = Project(owner_id=other_owner.id, category_id=cat.id, title="X", summary="S " * 3,
                          description="D " * 20, stage="mvp", amount_required="1",
                          status=ProjectStatus.APPROVED)
        db.session.add(foreign)
        db.session.commit()
        r = client.post("/api/v1/contacts",
                        json={"recipient_id": owner.id, "project_id": foreign.id, "message": "Hi"},
                        headers=_h(client, "inv@example.com"))
        assert_error(r, 422, "validation_error")

    def test_owner_cannot_create(self, client, owner, investor):
        r = client.post("/api/v1/contacts",
                        json={"recipient_id": investor.id, "message": "Hi"},
                        headers=_h(client, "own@example.com"))
        assert_error(r, 403, "forbidden")

    def test_blank_message_rejected(self, client, investor, owner):
        r = client.post("/api/v1/contacts",
                        json={"recipient_id": owner.id, "message": "   "},
                        headers=_h(client, "inv@example.com"))
        assert_error(r, 422, "validation_error")


class TestInboxOutbox:
    def test_investor_outbox(self, client, investor, owner):
        client.post("/api/v1/contacts",
                    json={"recipient_id": owner.id, "message": "Hi"},
                    headers=_h(client, "inv@example.com"))
        r = client.get("/api/v1/contacts/outbox", headers=_h(client, "inv@example.com"))
        assert r.status_code == 200
        assert r.get_json()["pagination"]["total"] == 1

    def test_owner_inbox(self, client, investor, owner):
        client.post("/api/v1/contacts",
                    json={"recipient_id": owner.id, "message": "Hi"},
                    headers=_h(client, "inv@example.com"))
        r = client.get("/api/v1/contacts/inbox", headers=_h(client, "own@example.com"))
        assert r.status_code == 200
        assert r.get_json()["pagination"]["total"] == 1

    def test_owner_cannot_use_outbox(self, client, owner):
        assert_error(client.get("/api/v1/contacts/outbox", headers=_h(client, "own@example.com")),
                     403, "forbidden")

    def test_investor_cannot_use_inbox(self, client, investor):
        assert_error(client.get("/api/v1/contacts/inbox", headers=_h(client, "inv@example.com")),
                     403, "forbidden")


class TestRespond:
    def _create(self, client, investor, owner):
        r = client.post("/api/v1/contacts",
                        json={"recipient_id": owner.id, "message": "Hi"},
                        headers=_h(client, "inv@example.com"))
        return r.get_json()["contact"]["id"]

    def test_accept(self, client, investor, owner):
        rid = self._create(client, investor, owner)
        r = client.post(f"/api/v1/contacts/{rid}/accept", headers=_h(client, "own@example.com"))
        assert r.status_code == 200 and r.get_json()["contact"]["status"] == "accepted"

    def test_decline(self, client, investor, owner):
        rid = self._create(client, investor, owner)
        r = client.post(f"/api/v1/contacts/{rid}/decline", headers=_h(client, "own@example.com"))
        assert r.status_code == 200 and r.get_json()["contact"]["status"] == "declined"

    def test_double_respond_409(self, client, investor, owner):
        rid = self._create(client, investor, owner)
        client.post(f"/api/v1/contacts/{rid}/accept", headers=_h(client, "own@example.com"))
        assert_error(client.post(f"/api/v1/contacts/{rid}/accept", headers=_h(client, "own@example.com")),
                     409, "invalid_state")

    def test_only_recipient_can_respond(self, client, investor, owner, other_owner):
        rid = self._create(client, investor, owner)
        assert_error(client.post(f"/api/v1/contacts/{rid}/accept", headers=_h(client, "own2@example.com")),
                     404, "not_found")