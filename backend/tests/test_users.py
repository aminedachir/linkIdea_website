"""Step 5: own profile (GET/PATCH /users/me), @role_required, admin account management."""
from decimal import Decimal

import pytest
from flask import jsonify
from flask_jwt_extended import create_access_token, current_user
from sqlalchemy import select, text

from app.extensions import db
from app.models import Role, User
from app.services import users as users_service
from app.utils.auth import role_required
from helpers import (ADMIN_USERS, ME, REFRESH, assert_error, auth_headers, bearer, login, make_user)


@pytest.fixture()
def investor(app):
    return make_user("inv@example.com", Role.INVESTOR, full_name="Inv Estor")


@pytest.fixture()
def owner(app):
    return make_user("own@example.com", Role.OWNER, full_name="Own Er")


@pytest.fixture()
def admin(app):
    return make_user("admin@example.com", Role.ADMIN, full_name="Ad Min")


def reload(user_id):
    db.session.expire_all()
    return db.session.get(User, user_id)


# ================================================================ GET /users/me

class TestGetMe:
    def test_investor(self, client, investor):
        resp = client.get(ME, headers=auth_headers(client, "inv@example.com"))
        assert resp.status_code == 200
        user = resp.get_json()["user"]
        assert user["id"] == investor.id and user["email"] == "inv@example.com"
        assert user["role"] == "investor" and user["is_active"] is True
        assert set(user["profile"]) == {"title", "location", "bio", "background", "budget_min", "budget_max"}

    def test_owner(self, client, owner):
        user = client.get(ME, headers=auth_headers(client, "own@example.com")).get_json()["user"]
        assert user["role"] == "owner"
        assert set(user["profile"]) == {"location", "bio", "background"}

    def test_admin_has_no_profile(self, client, admin):
        user = client.get(ME, headers=auth_headers(client, "admin@example.com")).get_json()["user"]
        assert user["role"] == "admin" and "profile" not in user

    def test_never_exposes_hash(self, client, investor):
        resp = client.get(ME, headers=auth_headers(client, "inv@example.com"))
        raw = resp.get_data(as_text=True)
        assert "password" not in raw and "scrypt" not in raw

    def test_returns_only_own_data(self, client, investor, owner):
        user = client.get(ME, headers=auth_headers(client, "own@example.com")).get_json()["user"]
        assert user["id"] == owner.id

    def test_requires_authentication(self, client):
        assert_error(client.get(ME), 401, "authorization_required")
        assert_error(client.get(ME, headers=bearer("garbage")), 401, "invalid_token")

    def test_refresh_token_rejected(self, client, investor):
        tokens = login(client, "inv@example.com")
        assert_error(client.get(ME, headers=bearer(tokens["refresh_token"])), 401, "invalid_token")

    def test_revoked_token_rejected(self, client, investor):
        headers = auth_headers(client, "inv@example.com")
        client.delete("/api/v1/auth/logout", headers=headers)
        assert_error(client.get(ME, headers=headers), 401, "token_revoked")

    def test_wrong_method(self, client, investor):
        assert_error(client.post(ME, headers=auth_headers(client, "inv@example.com")), 405, "method_not_allowed")


# ================================================================ PATCH /users/me

class TestPatchMe:
    def test_investor_updates_everything(self, client, investor):
        body = {"full_name": "  New Name ", "phone": "0550 12 34 56", "title": "Angel", "bio": "About me",
                "location": "Oran", "background": "Finance", "budget_min": "1000", "budget_max": "50000.50"}
        resp = client.patch(ME, json=body, headers=auth_headers(client, "inv@example.com"))
        assert resp.status_code == 200, resp.get_json()
        user = resp.get_json()["user"]
        assert user["full_name"] == "New Name" and user["phone"] == "+213550123456"
        assert user["profile"] == {"title": "Angel", "bio": "About me", "location": "Oran", "background": "Finance",
                                   "budget_min": "1000.00", "budget_max": "50000.50"}
        stored = reload(investor.id)  # persisted, not just echoed
        assert stored.full_name == "New Name" and stored.phone == "+213550123456"
        assert stored.investor_profile.location == "Oran"
        assert stored.investor_profile.budget_max == Decimal("50000.50")

    def test_owner_updates(self, client, owner):
        resp = client.patch(ME, json={"bio": "Founder", "location": "Algiers", "background": "Tech"},
                            headers=auth_headers(client, "own@example.com"))
        assert resp.status_code == 200
        assert resp.get_json()["user"]["profile"] == {"bio": "Founder", "location": "Algiers", "background": "Tech"}
        assert reload(owner.id).owner_profile.bio == "Founder"

    def test_admin_updates_name_and_phone(self, client, admin):
        resp = client.patch(ME, json={"full_name": "Chief Admin", "phone": "+213 21 12 34 56"},
                            headers=auth_headers(client, "admin@example.com"))
        assert resp.status_code == 200
        assert resp.get_json()["user"]["full_name"] == "Chief Admin"
        assert reload(admin.id).phone == "+21321123456"

    def test_arabic_text_is_accepted(self, client, owner):
        resp = client.patch(ME, json={"full_name": "أمين بن علي", "bio": "رائد أعمال من الجزائر"},
                            headers=auth_headers(client, "own@example.com"))
        assert resp.status_code == 200
        assert reload(owner.id).full_name == "أمين بن علي"

    def test_partial_update_keeps_other_fields(self, client, investor):
        headers = auth_headers(client, "inv@example.com")
        client.patch(ME, json={"title": "Angel", "location": "Oran", "budget_min": "10"}, headers=headers)
        client.patch(ME, json={"bio": "Only the bio"}, headers=headers)
        profile = reload(investor.id).investor_profile
        assert (profile.title, profile.location, profile.bio) == ("Angel", "Oran", "Only the bio")
        assert profile.budget_min == Decimal("10")

    def test_null_and_blank_clear_optional_fields(self, client, investor):
        headers = auth_headers(client, "inv@example.com")
        client.patch(ME, json={"title": "Angel", "bio": "x", "phone": "0550123456", "budget_min": "5"}, headers=headers)
        resp = client.patch(ME, json={"title": None, "bio": "   ", "phone": "", "budget_min": None}, headers=headers)
        assert resp.status_code == 200
        user = resp.get_json()["user"]
        assert user["phone"] is None
        assert user["profile"]["title"] is None and user["profile"]["bio"] is None
        assert user["profile"]["budget_min"] is None

    def test_same_phone_as_own_is_not_a_conflict(self, client, investor):
        headers = auth_headers(client, "inv@example.com")
        assert client.patch(ME, json={"phone": "0550123456"}, headers=headers).status_code == 200
        assert client.patch(ME, json={"phone": "0550 12 34 56", "bio": "again"}, headers=headers).status_code == 200

    def test_phone_taken_by_someone_else(self, client, investor, owner):
        make_user("other@example.com", Role.OWNER, phone="+213550999999")
        resp = client.patch(ME, json={"phone": "0550 99 99 99"}, headers=auth_headers(client, "inv@example.com"))
        err = assert_error(resp, 409, "conflict")
        assert "phone" in err["details"]
        assert reload(investor.id).phone is None

    def test_failed_update_changes_nothing(self, client, investor):
        """The whole PATCH is atomic: a conflict on phone must not apply the other fields."""
        make_user("other@example.com", Role.OWNER, phone="+213550999999")
        resp = client.patch(ME, json={"full_name": "Changed", "bio": "Changed", "phone": "0550999999"},
                            headers=auth_headers(client, "inv@example.com"))
        assert resp.status_code == 409
        stored = reload(investor.id)
        assert stored.full_name == "Inv Estor" and stored.investor_profile.bio is None

    def test_commit_failure_rolls_back(self, client, investor, monkeypatch):
        headers = auth_headers(client, "inv@example.com")
        real_commit = db.session.commit

        def boom():
            raise RuntimeError("db down")

        monkeypatch.setattr(db.session, "commit", boom)
        assert_error(client.patch(ME, json={"full_name": "Changed"}, headers=headers), 500, "server_error")
        monkeypatch.setattr(db.session, "commit", real_commit)
        assert reload(investor.id).full_name == "Inv Estor"
        assert client.get(ME, headers=headers).status_code == 200  # session still usable

    # ---- invalid data

    @pytest.mark.parametrize("body", [
        {},
        {"full_name": None}, {"full_name": ""}, {"full_name": " "}, {"full_name": "A"}, {"full_name": "x" * 151},
        {"full_name": 123}, {"full_name": ["a"]},
        {"phone": "123"}, {"phone": "abc"}, {"phone": 5550123456}, {"phone": "0550 12"},
        {"title": "x" * 151}, {"location": "x" * 151}, {"bio": "x" * 5001}, {"background": "x" * 5001},
        {"bio": 12}, {"location": {"a": 1}},
        {"budget_min": "-1"}, {"budget_max": "-0.01"}, {"budget_min": "abc"}, {"budget_min": "1000000000000"},
        {"budget_max": [1]},
        {"budget_min": "500", "budget_max": "100"},
    ])
    def test_invalid_data_is_rejected(self, client, investor, body):
        resp = client.patch(ME, json=body, headers=auth_headers(client, "inv@example.com"))
        err = assert_error(resp, 422, "validation_error")
        assert err["details"]
        stored = reload(investor.id)
        assert stored.full_name == "Inv Estor" and stored.phone is None

    def test_money_is_rounded_to_two_places_like_registration(self, client, investor):
        resp = client.patch(ME, json={"budget_min": "1.234"}, headers=auth_headers(client, "inv@example.com"))
        assert resp.status_code == 200 and resp.get_json()["user"]["profile"]["budget_min"] == "1.23"

    def test_budget_range_checked_against_stored_value(self, client, investor):
        headers = auth_headers(client, "inv@example.com")
        client.patch(ME, json={"budget_min": "1000", "budget_max": "5000"}, headers=headers)
        resp = client.patch(ME, json={"budget_max": "500"}, headers=headers)  # only max sent; min is stored
        err = assert_error(resp, 422, "validation_error")
        assert "budget_max" in err["details"]
        resp = client.patch(ME, json={"budget_min": "9000"}, headers=headers)
        assert_error(resp, 422, "validation_error")
        profile = reload(investor.id).investor_profile
        assert (profile.budget_min, profile.budget_max) == (Decimal("1000"), Decimal("5000"))

    @pytest.mark.parametrize("kwargs", [{}, {"data": "nope", "content_type": "application/json"}, {"json": [1]},
                                        {"json": "str"}])
    def test_invalid_json(self, client, investor, kwargs):
        assert_error(client.patch(ME, headers=auth_headers(client, "inv@example.com"), **kwargs), 400, "invalid_json")

    # ---- protected fields

    @pytest.mark.parametrize("field,value", [
        ("email", "hacker@example.com"), ("role", "admin"), ("is_active", False), ("is_active", True),
        ("id", 999), ("password", "NewPassw0rd1"), ("password_hash", "x"), ("avatar_path", "/etc/passwd"),
        ("created_at", "2020-01-01T00:00:00"), ("updated_at", "2020-01-01T00:00:00"), ("user_id", 999),
        ("profile", {"bio": "x"}), ("sectors", [1]),
    ])
    def test_protected_fields_cannot_be_changed(self, client, investor, field, value):
        resp = client.patch(ME, json={"bio": "ok", field: value}, headers=auth_headers(client, "inv@example.com"))
        err = assert_error(resp, 422, "validation_error")
        assert field in err["details"]
        stored = reload(investor.id)
        assert stored.email == "inv@example.com" and stored.role == "investor" and stored.is_active is True
        assert stored.id == investor.id and stored.avatar_path is None
        assert stored.investor_profile.bio is None  # the valid field in the same request was NOT applied

    def test_cannot_escalate_to_admin(self, client, investor):
        headers = auth_headers(client, "inv@example.com")
        client.patch(ME, json={"role": "admin"}, headers=headers)
        assert_error(client.get(ADMIN_USERS, headers=headers), 403, "forbidden")

    @pytest.mark.parametrize("field", ["title", "budget_min", "budget_max"])
    def test_owner_cannot_set_investor_fields(self, client, owner, field):
        value = "10" if field.startswith("budget") else "x"
        resp = client.patch(ME, json={field: value}, headers=auth_headers(client, "own@example.com"))
        assert field in assert_error(resp, 422, "validation_error")["details"]

    @pytest.mark.parametrize("field", ["title", "bio", "location", "background", "budget_min"])
    def test_admin_cannot_set_profile_fields(self, client, admin, field):
        resp = client.patch(ME, json={field: "10"}, headers=auth_headers(client, "admin@example.com"))
        assert field in assert_error(resp, 422, "validation_error")["details"]

    def test_claims_in_token_do_not_choose_the_schema(self, client, owner):
        forged = create_access_token(identity=str(owner.id), additional_claims={"role": "investor"})
        resp = client.patch(ME, json={"budget_min": "10"}, headers=bearer(forged))
        assert_error(resp, 422, "validation_error")  # still validated as an owner

    def test_missing_profile_row_is_created(self, client, investor):
        db.session.execute(text("DELETE FROM investor_profiles WHERE user_id = :i"), {"i": investor.id})
        db.session.commit()
        db.session.expire_all()
        resp = client.patch(ME, json={"bio": "Recreated"}, headers=auth_headers(client, "inv@example.com"))
        assert resp.status_code == 200
        assert reload(investor.id).investor_profile.bio == "Recreated"

    # ---- unauthorized

    def test_requires_authentication(self, client):
        assert_error(client.patch(ME, json={"bio": "x"}), 401, "authorization_required")
        assert_error(client.patch(ME, json={"bio": "x"}, headers=bearer("garbage")), 401, "invalid_token")

    def test_cannot_touch_another_users_profile(self, client, investor, owner):
        """There is no id in the URL: PATCH /users/me only ever edits the token's own user."""
        client.patch(ME, json={"full_name": "Hijacked", "bio": "x"}, headers=auth_headers(client, "own@example.com"))
        assert reload(investor.id).full_name == "Inv Estor"
        assert client.patch("/api/v1/users/%d" % investor.id, json={"full_name": "X"},
                            headers=auth_headers(client, "own@example.com")).status_code in (404, 405)


# ================================================================ @role_required

@pytest.fixture()
def probes(app):
    """Test-only endpoints protected with each flavour of @role_required (must be added before any request)."""
    for name, roles in {"admin": ("admin",), "investor": ("investor",), "owner": ("owner",),
                        "inv_own": ("investor", "owner")}.items():
        def view():
            return jsonify(id=current_user.id, role=current_user.role)
        view.__name__ = f"probe_{name}"
        app.add_url_rule(f"/_rbac/{name}", f"probe_{name}", role_required(*roles)(view))


MATRIX = [  # (probe, role, allowed)
    ("admin", "admin", True), ("admin", "investor", False), ("admin", "owner", False),
    ("investor", "investor", True), ("investor", "owner", False), ("investor", "admin", False),
    ("owner", "owner", True), ("owner", "investor", False), ("owner", "admin", False),
    ("inv_own", "investor", True), ("inv_own", "owner", True), ("inv_own", "admin", False),
]


class TestRoleRequired:
    @pytest.mark.parametrize("probe,role,allowed", MATRIX)
    def test_matrix(self, client, probes, probe, role, allowed):
        make_user(f"{role}@example.com", role)
        resp = client.get(f"/_rbac/{probe}", headers=auth_headers(client, f"{role}@example.com"))
        if allowed:
            assert resp.status_code == 200 and resp.get_json()["role"] == role
        else:
            err = assert_error(resp, 403, "forbidden")
            assert "permission" in err["message"].lower()

    def test_unauthenticated_is_401_not_403(self, client, probes):
        assert_error(client.get("/_rbac/admin"), 401, "authorization_required")
        assert_error(client.get("/_rbac/admin", headers=bearer("garbage")), 401, "invalid_token")

    def test_refresh_token_is_not_accepted(self, client, probes, admin):
        tokens = login(client, "admin@example.com")
        assert_error(client.get("/_rbac/admin", headers=bearer(tokens["refresh_token"])), 401, "invalid_token")

    def test_inactive_user_gets_account_inactive_even_with_right_role(self, client, probes, admin):
        headers = auth_headers(client, "admin@example.com")
        admin.is_active = False
        db.session.commit()
        assert_error(client.get("/_rbac/admin", headers=headers), 403, "account_inactive")

    def test_deleted_user_is_401(self, client, probes, admin):
        headers = auth_headers(client, "admin@example.com")
        db.session.delete(admin)
        db.session.commit()
        assert_error(client.get("/_rbac/admin", headers=headers), 401, "user_not_found")

    def test_role_comes_from_database_not_claims(self, client, probes, investor):
        forged = create_access_token(identity=str(investor.id), additional_claims={"role": "admin"})
        assert_error(client.get("/_rbac/admin", headers=bearer(forged)), 403, "forbidden")

    def test_role_change_takes_effect_immediately(self, client, probes, investor):
        headers = auth_headers(client, "inv@example.com")
        assert client.get("/_rbac/investor", headers=headers).status_code == 200
        investor.role = Role.ADMIN
        db.session.commit()
        assert_error(client.get("/_rbac/investor", headers=headers), 403, "forbidden")
        assert client.get("/_rbac/admin", headers=headers).status_code == 200

    @pytest.mark.parametrize("args", [(), ("superuser",), ("admin", "root"), ("",), (None,)])
    def test_misconfiguration_fails_at_import_time(self, args):
        with pytest.raises(ValueError):
            role_required(*args)


# ================================================================ admin: list / detail

ENDPOINTS = [("get", ADMIN_USERS), ("get", ADMIN_USERS + "/1"), ("post", ADMIN_USERS + "/1/activate"),
             ("post", ADMIN_USERS + "/1/deactivate")]


class TestAdminAccess:
    @pytest.mark.parametrize("method,url", ENDPOINTS)
    def test_unauthenticated(self, client, method, url):
        assert_error(getattr(client, method)(url), 401, "authorization_required")

    @pytest.mark.parametrize("method,url", ENDPOINTS)
    @pytest.mark.parametrize("role", ["investor", "owner"])
    def test_non_admins_are_forbidden(self, client, role, method, url):
        make_user(f"{role}@example.com", role)
        resp = getattr(client, method)(url, headers=auth_headers(client, f"{role}@example.com"))
        assert_error(resp, 403, "forbidden")

    @pytest.mark.parametrize("method,url", ENDPOINTS)
    def test_refresh_token_rejected(self, client, admin, method, url):
        tokens = login(client, "admin@example.com")
        assert_error(getattr(client, method)(url, headers=bearer(tokens["refresh_token"])), 401, "invalid_token")

    def test_forbidden_request_changes_nothing(self, client, investor, owner):
        resp = client.post(f"{ADMIN_USERS}/{owner.id}/deactivate", headers=auth_headers(client, "inv@example.com"))
        assert resp.status_code == 403
        assert reload(owner.id).is_active is True

    def test_deactivated_admin_loses_admin_access(self, client, admin):
        headers = auth_headers(client, "admin@example.com")
        assert client.get(ADMIN_USERS, headers=headers).status_code == 200
        admin.is_active = False
        db.session.commit()
        assert_error(client.get(ADMIN_USERS, headers=headers), 403, "account_inactive")


@pytest.fixture()
def many_users(app):
    """1 admin + 12 investors + 12 owners = 25 users."""
    make_user("admin@example.com", Role.ADMIN, full_name="Ad Min")
    for i in range(12):
        make_user(f"inv{i:02d}@example.com", Role.INVESTOR, full_name=f"Investor {i:02d}")
        make_user(f"own{i:02d}@example.com", Role.OWNER, full_name=f"Owner {i:02d}")


class TestAdminList:
    def get(self, client, query="", email="admin@example.com"):
        return client.get(ADMIN_USERS + query, headers=auth_headers(client, email))

    def test_defaults_and_envelope(self, client, many_users):
        resp = self.get(client)
        assert resp.status_code == 200
        body = resp.get_json()
        assert set(body) == {"users", "pagination"}
        assert body["pagination"] == {"page": 1, "per_page": 20, "total": 25, "pages": 2}
        assert len(body["users"]) == 20

    def test_pagination_pages(self, client, many_users):
        p1 = self.get(client, "?page=1&per_page=10").get_json()
        p3 = self.get(client, "?page=3&per_page=10").get_json()
        assert len(p1["users"]) == 10 and len(p3["users"]) == 5
        assert p3["pagination"] == {"page": 3, "per_page": 10, "total": 25, "pages": 3}

    def test_pages_are_disjoint_and_complete(self, client, many_users):
        seen = []
        for page in (1, 2, 3, 4, 5):
            seen += [u["id"] for u in self.get(client, f"?page={page}&per_page=6").get_json()["users"]]
        assert len(seen) == 25 and len(set(seen)) == 25

    def test_page_past_the_end_is_empty_not_an_error(self, client, many_users):
        body = self.get(client, "?page=99&per_page=10").get_json()
        assert body["users"] == [] and body["pagination"]["total"] == 25 and body["pagination"]["page"] == 99

    def test_empty_result_has_zero_pages(self, client, many_users):
        body = self.get(client, "?q=nomatchatall").get_json()
        assert body["users"] == [] and body["pagination"] == {"page": 1, "per_page": 20, "total": 0, "pages": 0}

    @pytest.mark.parametrize("query", ["?page=0", "?page=-1", "?page=abc", "?page=1.5", "?per_page=0", "?per_page=101",
                                      "?per_page=x", "?role=superuser", "?is_active=maybe", "?sort=password_hash",
                                      "?sort=-role", "?unknown=1", "?q=" + "x" * 101, "?page=99999999999"])
    def test_invalid_query_params(self, client, many_users, query):
        err = assert_error(self.get(client, query), 422, "validation_error")
        assert err["details"]

    def test_max_per_page_allowed(self, client, many_users):
        assert self.get(client, "?per_page=100").status_code == 200

    def test_filter_by_role(self, client, many_users):
        body = self.get(client, "?role=investor&per_page=100").get_json()
        assert body["pagination"]["total"] == 12 and {u["role"] for u in body["users"]} == {"investor"}

    def test_filter_by_is_active(self, client, many_users):
        db.session.execute(text("UPDATE users SET is_active = :f WHERE email LIKE 'own0%'"), {"f": False})
        db.session.commit()
        inactive = self.get(client, "?is_active=false&per_page=100").get_json()
        assert inactive["pagination"]["total"] == 10 and all(not u["is_active"] for u in inactive["users"])
        active = self.get(client, "?is_active=true&per_page=100").get_json()
        assert active["pagination"]["total"] == 15

    def test_filters_combine(self, client, many_users):
        body = self.get(client, "?role=owner&q=Owner 0&per_page=100").get_json()
        assert body["pagination"]["total"] == 10

    def test_search(self, client, many_users):
        assert self.get(client, "?q=inv03").get_json()["pagination"]["total"] == 1       # email
        assert self.get(client, "?q=INVESTOR 07").get_json()["pagination"]["total"] == 1  # name, case-insensitive
        assert self.get(client, "?q=example.com").get_json()["pagination"]["total"] == 25

    def test_search_by_phone(self, client, many_users):
        make_user("ph@example.com", Role.OWNER, phone="+213661112233")
        assert self.get(client, "?q=661112").get_json()["pagination"]["total"] == 1

    @pytest.mark.parametrize("q", ["%", "_", "\\"])
    def test_search_wildcards_are_literal(self, client, many_users, q):
        assert self.get(client, f"?q={q}").get_json()["pagination"]["total"] == 0

    def test_sorting(self, client, many_users):
        asc = [u["email"] for u in self.get(client, "?sort=email&per_page=100").get_json()["users"]]
        assert asc == sorted(asc)
        desc = [u["full_name"] for u in self.get(client, "?sort=-full_name&per_page=100").get_json()["users"]]
        assert desc == sorted(desc, reverse=True)
        ids = [u["id"] for u in self.get(client, "?sort=id&per_page=100").get_json()["users"]]
        assert ids == sorted(ids)

    def test_default_sort_is_newest_first(self, client, many_users):
        ids = [u["id"] for u in self.get(client, "?per_page=100").get_json()["users"]]
        assert ids == sorted(ids, reverse=True)

    def test_items_have_profiles_and_no_hash(self, client, many_users):
        resp = self.get(client, "?per_page=100")
        users = resp.get_json()["users"]
        assert all(("profile" in u) == (u["role"] != "admin") for u in users)
        raw = resp.get_data(as_text=True)
        assert "password" not in raw and "scrypt" not in raw

    def test_includes_inactive_users(self, client, many_users):
        make_user("off@example.com", Role.OWNER, is_active=False)
        assert self.get(client, "?q=off@example").get_json()["pagination"]["total"] == 1


class TestAdminDetail:
    @pytest.mark.parametrize("email,role", [("inv@example.com", "investor"), ("own@example.com", "owner"),
                                            ("admin@example.com", "admin")])
    def test_view_each_role(self, client, admin, investor, owner, email, role):
        target = db.session.scalar(select(User).where(User.email == email))
        resp = client.get(f"{ADMIN_USERS}/{target.id}", headers=auth_headers(client, "admin@example.com"))
        assert resp.status_code == 200
        user = resp.get_json()["user"]
        assert user["id"] == target.id and user["role"] == role and "password" not in resp.get_data(as_text=True)

    def test_view_inactive_user(self, client, admin):
        off = make_user("off@example.com", Role.OWNER, is_active=False)
        user = client.get(f"{ADMIN_USERS}/{off.id}", headers=auth_headers(client, "admin@example.com")).get_json()["user"]
        assert user["is_active"] is False

    @pytest.mark.parametrize("uid", ["999999", "0", "-1", "abc", "1.5", "99999999999", str(2**31), str(2**63)])
    def test_unknown_or_invalid_ids_are_404(self, client, admin, uid):
        resp = client.get(f"{ADMIN_USERS}/{uid}", headers=auth_headers(client, "admin@example.com"))
        assert_error(resp, 404, "not_found")


# ================================================================ admin: activate / deactivate

class TestActivation:
    def act(self, client, user_id, action, email="admin@example.com"):
        return client.post(f"{ADMIN_USERS}/{user_id}/{action}", headers=auth_headers(client, email))

    def test_deactivate(self, client, admin, investor):
        resp = self.act(client, investor.id, "deactivate")
        assert resp.status_code == 200
        assert resp.get_json()["user"]["id"] == investor.id and resp.get_json()["user"]["is_active"] is False
        assert reload(investor.id).is_active is False

    def test_activate(self, client, admin):
        off = make_user("off@example.com", Role.OWNER, is_active=False)
        resp = self.act(client, off.id, "activate")
        assert resp.status_code == 200 and resp.get_json()["user"]["is_active"] is True
        assert reload(off.id).is_active is True

    def test_deactivate_already_inactive_is_409(self, client, admin):
        off = make_user("off@example.com", Role.OWNER, is_active=False)
        assert_error(self.act(client, off.id, "deactivate"), 409, "invalid_state")
        assert reload(off.id).is_active is False

    def test_activate_already_active_is_409(self, client, admin, investor):
        assert_error(self.act(client, investor.id, "activate"), 409, "invalid_state")

    def test_cannot_deactivate_self(self, client, admin):
        err = assert_error(self.act(client, admin.id, "deactivate"), 403, "self_deactivation_forbidden")
        assert "own account" in err["message"]
        assert reload(admin.id).is_active is True
        # and the admin still works afterwards
        assert client.get(ADMIN_USERS, headers=auth_headers(client, "admin@example.com")).status_code == 200

    def test_self_activate_is_just_a_state_conflict(self, client, admin):
        assert_error(self.act(client, admin.id, "activate"), 409, "invalid_state")

    def test_admin_can_deactivate_another_admin(self, client, admin):
        other = make_user("admin2@example.com", Role.ADMIN)
        assert self.act(client, other.id, "deactivate").status_code == 200
        assert reload(other.id).is_active is False
        assert reload(admin.id).is_active is True

    @pytest.mark.parametrize("uid", ["999999", "0", "-5", "abc", "99999999999", str(2**31)])
    @pytest.mark.parametrize("action", ["activate", "deactivate"])
    def test_unknown_or_invalid_target(self, client, admin, uid, action):
        resp = client.post(f"{ADMIN_USERS}/{uid}/{action}", headers=auth_headers(client, "admin@example.com"))
        assert_error(resp, 404, "not_found")

    def test_wrong_method(self, client, admin, investor):
        resp = client.get(f"{ADMIN_USERS}/{investor.id}/deactivate", headers=auth_headers(client, "admin@example.com"))
        assert_error(resp, 405, "method_not_allowed")

    def test_request_body_cannot_change_other_fields(self, client, admin, investor):
        resp = client.post(f"{ADMIN_USERS}/{investor.id}/deactivate", json={"role": "admin", "email": "x@y.zz"},
                           headers=auth_headers(client, "admin@example.com"))
        assert resp.status_code == 200
        stored = reload(investor.id)
        assert stored.role == "investor" and stored.email == "inv@example.com"

    def test_commit_failure_rolls_back_and_session_recovers(self, client, admin, investor, monkeypatch):
        headers = auth_headers(client, "admin@example.com")
        real_commit = db.session.commit
        monkeypatch.setattr(db.session, "commit", lambda: (_ for _ in ()).throw(RuntimeError("db down")))
        assert_error(client.post(f"{ADMIN_USERS}/{investor.id}/deactivate", headers=headers), 500, "server_error")
        monkeypatch.setattr(db.session, "commit", real_commit)
        assert reload(investor.id).is_active is True
        assert self.act(client, investor.id, "deactivate").status_code == 200

    def test_service_rejects_self_deactivation_directly(self, admin):
        with pytest.raises(Exception) as exc:
            users_service.set_user_active(admin, admin.id, False)
        assert exc.value.code == "self_deactivation_forbidden"
        assert reload(admin.id).is_active is True


class TestDeactivatedUsersAreLockedOut:
    """The point of deactivating: an existing session stops working immediately, in every endpoint."""

    def test_existing_tokens_stop_working(self, client, admin, investor):
        tokens = login(client, "inv@example.com")
        headers = bearer(tokens["access_token"])
        assert client.get(ME, headers=headers).status_code == 200

        client.post(f"{ADMIN_USERS}/{investor.id}/deactivate", headers=auth_headers(client, "admin@example.com"))

        assert_error(client.get(ME, headers=headers), 403, "account_inactive")
        assert_error(client.patch(ME, json={"bio": "x"}, headers=headers), 403, "account_inactive")
        assert_error(client.delete("/api/v1/auth/logout", headers=headers), 403, "account_inactive")
        assert_error(client.post(REFRESH, headers=bearer(tokens["refresh_token"])), 403, "account_inactive")
        assert_error(client.get(ADMIN_USERS, headers=headers), 403, "account_inactive")  # not "forbidden"
        assert_error(client.post("/api/v1/auth/login", json={"email": "inv@example.com", "password": "Passw0rd1"}),
                     403, "account_inactive")
        assert reload(investor.id).investor_profile.bio is None

    def test_reactivation_restores_access_with_the_same_token(self, client, admin, owner):
        headers = auth_headers(client, "own@example.com")
        admin_headers = auth_headers(client, "admin@example.com")
        client.post(f"{ADMIN_USERS}/{owner.id}/deactivate", headers=admin_headers)
        assert client.get(ME, headers=headers).status_code == 403
        client.post(f"{ADMIN_USERS}/{owner.id}/activate", headers=admin_headers)
        assert client.get(ME, headers=headers).status_code == 200

    def test_deactivated_admin_cannot_reactivate_themselves(self, client, admin):
        other = make_user("admin2@example.com", Role.ADMIN)
        h1 = auth_headers(client, "admin@example.com")
        h2 = auth_headers(client, "admin2@example.com")
        client.post(f"{ADMIN_USERS}/{admin.id}/deactivate", headers=h2)
        assert_error(client.post(f"{ADMIN_USERS}/{admin.id}/activate", headers=h1), 403, "account_inactive")
        assert reload(admin.id).is_active is False
        assert other.is_active is True

    def test_deleted_user_cannot_use_me(self, client, investor):
        headers = auth_headers(client, "inv@example.com")
        db.session.delete(investor)
        db.session.commit()
        assert_error(client.get(ME, headers=headers), 401, "user_not_found")
        assert_error(client.patch(ME, json={"bio": "x"}, headers=headers), 401, "user_not_found")
