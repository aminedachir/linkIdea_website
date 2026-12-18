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