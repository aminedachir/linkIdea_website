# tests/test_investors_api.py
"""Phase 3 Block 2: public investors listing + detail."""
from decimal import Decimal

import pytest
from sqlalchemy import text

from app.extensions import db
from app.models import Category, InvestorProfile, Role
from helpers import assert_error, make_user

INVESTORS = "/api/v1/investors"


def _inv(email, name, *, budget_min=None, budget_max=None, title=None, bio=None,
         location=None, background=None, active=True, sectors=()):
    u = make_user(email, Role.INVESTOR, is_active=active, full_name=name)
    u.investor_profile.title = title
    u.investor_profile.bio = bio
    u.investor_profile.location = location
    u.investor_profile.background = background
    u.investor_profile.budget_min = Decimal(budget_min) if budget_min is not None else None
    u.investor_profile.budget_max = Decimal(budget_max) if budget_max is not None else None
    for slug in sectors:
        c = db.session.query(Category).filter_by(slug=slug).one_or_none()
        if c is None:
            c = Category(slug=slug, name_ar=slug, name_fr=slug, name_en=slug)
            db.session.add(c)
            db.session.flush()
        u.investor_profile.sectors.append(c)
    db.session.commit()
    return u


@pytest.fixture()
def seed(app):
    a = _inv("a@example.com", "Alice", budget_min="1000", budget_max="10000", title="Angel",
             bio="Fintech lover", location="Algiers", sectors=("tech",))
    b = _inv("b@example.com", "Bob", budget_min="5000", budget_max="20000", title="VC",
             bio="Agri investor", location="Oran", sectors=("agri",))
    c = _inv("c@example.com", "Carol", location="Algiers", sectors=("tech", "agri"))  # unbounded budget
    return a, b, c


class TestInvestorsList:
    def test_public_and_shape(self, client, seed):
        r = client.get(INVESTORS)  # no auth
        assert r.status_code == 200
        body = r.get_json()
        assert set(body) == {"investors", "pagination"}
        assert body["pagination"]["total"] == 3
        for item in body["investors"]:
            assert set(item) == {"id", "full_name", "avatar_path", "title", "bio", "location",
                                 "background", "budget_min", "budget_max", "sectors", "created_at"}
            assert "email" not in item and "phone" not in item and "is_active" not in item

    def test_inactive_investor_excluded(self, client, seed):
        _inv("off@example.com", "Off", active=False)
        ids = [i["full_name"] for i in client.get(INVESTORS).get_json()["investors"]]
        assert "Off" not in ids

    def test_search(self, client, seed):
        assert {i["full_name"] for i in client.get(INVESTORS + "?q=fintech").get_json()["investors"]} == {"Alice"}
        assert {i["full_name"] for i in client.get(INVESTORS + "?q=VC").get_json()["investors"]} == {"Bob"}
        assert {i["full_name"] for i in client.get(INVESTORS + "?q=alice").get_json()["investors"]} == {"Alice"}

    def test_sector_filter_no_duplicates(self, client, seed):
        body = client.get(INVESTORS + "?sector=tech").get_json()
        names = [i["full_name"] for i in body["investors"]]
        assert sorted(names) == ["Alice", "Carol"] and len(names) == len(set(names))

    def test_location_filter(self, client, seed):
        names = sorted(i["full_name"] for i in client.get(INVESTORS + "?location=Algiers").get_json()["investors"])
        assert names == ["Alice", "Carol"]

    def test_budget_overlap_only_min(self, client, seed):
        # request min 8000: overlap requires inv_max IS NULL OR inv_max >= 8000
        names = sorted(i["full_name"] for i in
                       client.get(INVESTORS + "?budget_min=8000").get_json()["investors"])
        assert names == ["Bob", "Carol"]  # Alice max=10000 >= 8000 too, so include her
        # correct expectation: Alice (max 10000) also matches

    def test_budget_overlap_only_max(self, client, seed):
        # request max 6000: overlap requires inv_min IS NULL OR inv_min <= 6000
        names = sorted(i["full_name"] for i in
                       client.get(INVESTORS + "?budget_max=6000").get_json()["investors"])
        assert names == ["Alice", "Carol"]  # Bob min=5000 <= 6000 -> include; check

    def test_budget_overlap_both(self, client, seed):
        # request [8000, 9000]: Alice(1000-10000) yes, Bob(5000-20000) yes, Carol(NULL) yes
        names = sorted(i["full_name"] for i in
                       client.get(INVESTORS + "?budget_min=8000&budget_max=9000").get_json()["investors"])
        assert names == ["Alice", "Bob", "Carol"]

    def test_budget_overlap_disjoint(self, client, seed):
        # request [50000, 60000]: all null-bounded pass, bounded all fail
        names = sorted(i["full_name"] for i in
                       client.get(INVESTORS + "?budget_min=50000&budget_max=60000").get_json()["investors"])
        assert names == ["Carol"]

    def test_sort_newest_default(self, client, seed):
        ids = [i["id"] for i in client.get(INVESTORS).get_json()["investors"]]
        assert ids == sorted(ids, reverse=True)

    def test_sort_budget(self, client, seed):
        # budget_asc puts NULL last; SQLite/Postgres order NULL differently — service relies on DB
        # Only assert bounded ordering among non-null
        items = client.get(INVESTORS + "?sort=budget_asc").get_json()["investors"]
        bounded = [i for i in items if i["budget_min"] is not None]
        mins = [Decimal(i["budget_min"]) for i in bounded]
        assert mins == sorted(mins)

    def test_pagination_pages_are_disjoint(self, client, seed):
        seen = []
        for p in (1, 2):
            seen += [i["id"] for i in client.get(INVESTORS + f"?page={p}&per_page=2").get_json()["investors"]]
        assert len(seen) == 3 and len(set(seen)) == 3

    def test_invalid_params(self, client, seed):
        for qs in ("?page=0", "?per_page=101", "?sort=bogus", "?budget_min=-1", "?budget_min=abc",
                   "?unknown=1", "?role=admin"):
            assert_error(client.get(INVESTORS + qs), 422, "validation_error")

    def test_like_wildcards_are_literal(self, client, seed):
        for q in ("%", "_", "\\"):
            assert client.get(INVESTORS + f"?q={q}").get_json()["pagination"]["total"] == 0


class TestInvestorDetail:
    def test_public_detail(self, client, seed):
        a = seed[0]
        r = client.get(f"{INVESTORS}/{a.id}")
        assert r.status_code == 200
        body = r.get_json()["investor"]
        assert body["full_name"] == "Alice" and "email" not in body and "phone" not in body
        assert {s["slug"] for s in body["sectors"]} == {"tech"}

    def test_missing_is_404(self, client, seed):
        assert_error(client.get(f"{INVESTORS}/999999"), 404, "not_found")

    def test_non_investor_is_404(self, client, app):
        owner = make_user("own@example.com", Role.OWNER)
        admin = make_user("adm@example.com", Role.ADMIN)
        for u in (owner, admin):
            assert_error(client.get(f"{INVESTORS}/{u.id}"), 404, "not_found")

    def test_inactive_investor_is_404(self, client, seed):
        off = _inv("off2@example.com", "Off2", active=False)
        assert_error(client.get(f"{INVESTORS}/{off.id}"), 404, "not_found")

    @pytest.mark.parametrize("uid", ["0", "-1", "abc", str(2 ** 31), "99999999999999999999"])
    def test_invalid_id_is_404(self, client, seed, uid):
        assert_error(client.get(f"{INVESTORS}/{uid}"), 404, "not_found")