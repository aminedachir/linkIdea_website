# tests/test_projects_api.py
"""Phase 3 Block 2: public projects listing + role-aware detail."""
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Category, Project, ProjectStage, ProjectStatus, Role
from helpers import assert_error, auth_headers, make_user

PROJECTS = "/api/v1/projects"


@pytest.fixture()
def cat(app):
    c = Category(slug="tech", name_ar="ت", name_fr="Tech", name_en="Tech")
    db.session.add(c)
    db.session.commit()
    return c


def _owner(email="owner@example.com"):
    return make_user(email, Role.OWNER, full_name="Owner One", phone="+213550000001")


def _project(owner, cat, title="T", *, summary="S", description="D", stage=ProjectStage.MVP,
             amount="1000", status=ProjectStatus.APPROVED, location=None, rejection_reason=None):
    p = Project(owner_id=owner.id, category_id=cat.id, title=title, summary=summary,
                description=description, stage=stage, amount_required=Decimal(amount),
                status=status, location=location, rejection_reason=rejection_reason)
    db.session.add(p)
    db.session.commit()
    return p


class TestProjectsList:
    def test_approved_only_for_guest(self, client, cat):
        o = _owner()
        _project(o, cat, "A", status=ProjectStatus.APPROVED)
        _project(o, cat, "P", status=ProjectStatus.PENDING)
        _project(o, cat, "R", status=ProjectStatus.REJECTED)
        _project(o, cat, "H", status=ProjectStatus.HIDDEN)
        titles = [p["title"] for p in client.get(PROJECTS).get_json()["projects"]]
        assert titles == ["A"]

    def test_approved_only_for_owner_token(self, client, cat):
        o = _owner()
        _project(o, cat, "A", status=ProjectStatus.APPROVED)
        _project(o, cat, "P", status=ProjectStatus.PENDING)
        titles = [p["title"] for p in
                  client.get(PROJECTS, headers=auth_headers(client, "owner@example.com")).get_json()["projects"]]
        assert titles == ["A"]

    def test_approved_only_for_admin_token(self, client, cat):
        make_user("adm@example.com", Role.ADMIN)
        o = _owner()
        _project(o, cat, "A", status=ProjectStatus.APPROVED)
        _project(o, cat, "P", status=ProjectStatus.PENDING)
        titles = [p["title"] for p in
                  client.get(PROJECTS, headers=auth_headers(client, "adm@example.com")).get_json()["projects"]]
        assert titles == ["A"]

    def test_public_shape_no_private_owner_fields(self, client, cat):
        o = _owner()
        _project(o, cat, "A")
        item = client.get(PROJECTS).get_json()["projects"][0]
        assert set(item["owner"]) == {"id", "full_name", "avatar_path"}
        for hidden in ("email", "phone", "is_active", "password_hash"):
            assert hidden not in item["owner"] and hidden not in item

    def test_search_title_summary_description(self, client, cat):
        o = _owner()
        _project(o, cat, "Solar Pump", summary="irrigation")
        _project(o, cat, "Other", description="uses SOLAR cells")
        titles = sorted(p["title"] for p in client.get(PROJECTS + "?q=solar").get_json()["projects"])
        assert titles == ["Other", "Solar Pump"]

    def test_category_stage_location(self, client, cat):
        o = _owner()
        _project(o, cat, "A", location="Algiers", stage=ProjectStage.MVP)
        _project(o, cat, "B", location="Oran", stage=ProjectStage.IDEA)
        assert [p["title"] for p in client.get(PROJECTS + "?category=tech").get_json()["projects"]] == ["A", "B"]
        assert [p["title"] for p in client.get(PROJECTS + "?stage=idea").get_json()["projects"]] == ["B"]
        assert [p["title"] for p in client.get(PROJECTS + "?location=alg").get_json()["projects"]] == ["A"]

    def test_amount_bounds(self, client, cat):
        o = _owner()
        _project(o, cat, "A", amount="100")
        _project(o, cat, "B", amount="5000")
        _project(o, cat, "C", amount="10000")
        assert [p["title"] for p in client.get(PROJECTS + "?amount_min=1000&amount_max=10000").get_json()["projects"]] == ["B", "C"]

    def test_sort_amount(self, client, cat):
        o = _owner()
        _project(o, cat, "A", amount="300")
        _project(o, cat, "B", amount="100")
        _project(o, cat, "C", amount="200")
        assert [p["title"] for p in client.get(PROJECTS + "?sort=amount_asc").get_json()["projects"]] == ["B", "C", "A"]
        assert [p["title"] for p in client.get(PROJECTS + "?sort=amount_desc").get_json()["projects"]] == ["A", "C", "B"]

    def test_pagination_disjoint(self, client, cat):
        o = _owner()
        for i in range(5):
            _project(o, cat, f"P{i}")
        seen = []
        for page in (1, 2, 3):
            seen += [p["id"] for p in client.get(PROJECTS + f"?page={page}&per_page=2").get_json()["projects"]]
        assert len(seen) == 5 and len(set(seen)) == 5

    @pytest.mark.parametrize("qs", ["?page=0", "?per_page=0", "?per_page=101", "?sort=bad",
                                    "?stage=scale", "?amount_min=-1", "?amount_min=x", "?status=pending", "?owner_id=1"])
    def test_invalid_params(self, client, cat, qs):
        assert_error(client.get(PROJECTS + qs), 422, "validation_error")

    def test_like_wildcards_literal(self, client, cat):
        o = _owner()
        _project(o, cat, "100% sure")
        _project(o, cat, "a_b")
        assert client.get(PROJECTS + "?q=%25").get_json()["pagination"]["total"] == 1
        assert client.get(PROJECTS + "?q=_").get_json()["pagination"]["total"] == 1


class TestProjectDetail:
    def test_guest_approved_200_pending_404(self, client, cat):
        o = _owner()
        a = _project(o, cat, "A", status=ProjectStatus.APPROVED)
        p = _project(o, cat, "P", status=ProjectStatus.PENDING)
        assert client.get(f"{PROJECTS}/{a.id}").status_code == 200
        assert_error(client.get(f"{PROJECTS}/{p.id}"), 404, "not_found")

    def test_investor_approved_200_pending_404(self, client, cat):
        make_user("inv@example.com", Role.INVESTOR)
        o = _owner()
        a = _project(o, cat, "A", status=ProjectStatus.APPROVED)
        p = _project(o, cat, "P", status=ProjectStatus.PENDING)
        h = auth_headers(client, "inv@example.com")
        assert client.get(f"{PROJECTS}/{a.id}", headers=h).status_code == 200
        assert_error(client.get(f"{PROJECTS}/{p.id}", headers=h), 404, "not_found")

    def test_owner_sees_own_pending_with_status_and_rejection(self, client, cat):
        o = _owner()
        p = _project(o, cat, "P", status=ProjectStatus.REJECTED, rejection_reason="Incomplete")
        h = auth_headers(client, "owner@example.com")
        r = client.get(f"{PROJECTS}/{p.id}", headers=h)
        assert r.status_code == 200
        body = r.get_json()["project"]
        assert body["status"] == "rejected" and body["rejection_reason"] == "Incomplete"

    def test_owner_cannot_see_other_owners_pending(self, client, cat):
        a = _owner("a@example.com")
        b = _owner("b@example.com")
        p = _project(a, cat, "P", status=ProjectStatus.PENDING)
        assert_error(client.get(f"{PROJECTS}/{p.id}", headers=auth_headers(client, "b@example.com")), 404, "not_found")

    def test_admin_sees_every_status(self, client, cat):
        make_user("adm@example.com", Role.ADMIN)
        o = _owner()
        h = auth_headers(client, "adm@example.com")
        for st in ProjectStatus.ALL:
            p = _project(o, cat, f"P-{st}", status=st)
            r = client.get(f"{PROJECTS}/{p.id}", headers=h)
            assert r.status_code == 200
            if st == ProjectStatus.APPROVED:
                assert "status" not in r.get_json()["project"]
            else:
                assert r.get_json()["project"]["status"] == st

    def test_approved_detail_never_exposes_status_or_rejection(self, client, cat):
        make_user("adm@example.com", Role.ADMIN)
        o = _owner()
        a = _project(o, cat, "A", status=ProjectStatus.APPROVED)
        for hdr in ({}, auth_headers(client, "owner@example.com"), auth_headers(client, "adm@example.com")):
            body = client.get(f"{PROJECTS}/{a.id}", headers=hdr).get_json()["project"]
            assert "status" not in body and "rejection_reason" not in body

    def test_private_owner_fields_never_exposed(self, client, cat):
        make_user("adm@example.com", Role.ADMIN)
        o = _owner()
        a = _project(o, cat, "A", status=ProjectStatus.APPROVED)
        for hdr in ({}, auth_headers(client, "owner@example.com"), auth_headers(client, "adm@example.com")):
            body = client.get(f"{PROJECTS}/{a.id}", headers=hdr).get_json()["project"]
            for hidden in ("email", "phone", "is_active"):
                assert hidden not in body["owner"]

    def test_missing_and_invalid_id_are_404(self, client, cat):
        for uid in ("999999", "0", "-1", "abc", str(2 ** 31)):
            assert_error(client.get(f"{PROJECTS}/{uid}"), 404, "not_found")

    def test_invalid_token_treated_as_guest(self, client, cat):
        o = _owner()
        a = _project(o, cat, "A", status=ProjectStatus.APPROVED)
        # A garbage token must not 401 on a public endpoint; viewer falls back to guest.
        r = client.get(f"{PROJECTS}/{a.id}", headers={"Authorization": "Bearer not-a-token"})
        assert r.status_code == 200

    def test_invalid_token_does_not_unlock_pending(self, client, cat):
        o = _owner()
        p = _project(o, cat, "P", status=ProjectStatus.PENDING)
        r = client.get(f"{PROJECTS}/{p.id}", headers={"Authorization": "Bearer not-a-token"})
        assert_error(r, 404, "not_found")