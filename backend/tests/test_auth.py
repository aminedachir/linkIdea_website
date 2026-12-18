"""Step 4: login, refresh, logout, token revocation, and DB-backed access checks."""
from datetime import datetime, timedelta, timezone

import pytest
from flask import jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, current_user, decode_token
from sqlalchemy import select

from app.extensions import db
from app.models import InvestorProfile, OwnerProfile, Role, TokenBlocklist, User
from app.services import auth as auth_service
from app.utils.auth import auth_required

PASSWORD = "Passw0rd1"
LOGIN = "/api/v1/auth/login"
REFRESH = "/api/v1/auth/refresh"
LOGOUT = "/api/v1/auth/logout"


# ---------------------------------------------------------------- helpers

def make_user(email="user@example.com", password=PASSWORD, role=Role.INVESTOR, is_active=True):
    user = User(email=email, full_name="Test User", role=role, is_active=is_active)
    user.set_password(password)
    if role == Role.INVESTOR:
        user.investor_profile = InvestorProfile()
    elif role == Role.OWNER:
        user.owner_profile = OwnerProfile()
    db.session.add(user)
    db.session.commit()
    return user


def do_login(client, email="user@example.com", password=PASSWORD):
    return client.post(LOGIN, json={"email": email, "password": password})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def assert_error(resp, status, code):
    assert resp.status_code == status, resp.get_json()
    body = resp.get_json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str) and body["error"]["message"]


@pytest.fixture()
def probe(app):
    """A test-only protected endpoint (Step 5 adds the real ones) built on auth_required."""

    def probe_view():
        return jsonify(id=current_user.id, role=current_user.role)

    app.add_url_rule("/_probe", "probe", auth_required(probe_view))
    return "/_probe"


@pytest.fixture()
def user(app):
    return make_user()


@pytest.fixture()
def tokens(probe, client, user):  # probe first: routes must be added before the first request
    resp = do_login(client)
    assert resp.status_code == 200
    return resp.get_json()


# ---------------------------------------------------------------- login

class TestLogin:
    @pytest.mark.parametrize("role", [Role.INVESTOR, Role.OWNER, Role.ADMIN])
    def test_success_for_every_role(self, client, app, role):
        make_user(role=role)
        resp = do_login(client)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["token_type"] == "Bearer"
        assert body["access_token"] and body["refresh_token"]
        assert body["access_token"] != body["refresh_token"]
        assert body["user"]["email"] == "user@example.com"
        assert body["user"]["role"] == role

    def test_response_never_exposes_password_hash(self, client, user):
        resp = do_login(client)
        assert "password" not in resp.get_json()["user"]
        raw = resp.get_data(as_text=True)
        assert "scrypt" not in raw and "password_hash" not in raw

    def test_token_types_and_identity(self, client, user, tokens):
        access = decode_token(tokens["access_token"])
        refresh = decode_token(tokens["refresh_token"])
        assert access["type"] == "access" and refresh["type"] == "refresh"
        assert access["sub"] == refresh["sub"] == str(user.id)
        assert access["jti"] != refresh["jti"]

    def test_tokens_carry_no_role_or_active_claims(self, client, user, tokens):
        for tok in (tokens["access_token"], tokens["refresh_token"]):
            claims = decode_token(tok)
            assert "role" not in claims and "is_active" not in claims
            assert "email" not in claims

    def test_email_is_normalized(self, client, user):
        assert do_login(client, email="  USER@Example.COM ").status_code == 200

    def test_incorrect_password(self, client, user):
        resp = do_login(client, password="WrongPassw0rd")
        assert_error(resp, 401, "invalid_credentials")
        assert "access_token" not in resp.get_json()

    def test_unknown_email(self, client, user):
        assert_error(do_login(client, email="nobody@example.com"), 401, "invalid_credentials")

    def test_unknown_email_and_wrong_password_are_indistinguishable(self, client, user):
        a = do_login(client, email="nobody@example.com").get_json()
        b = do_login(client, password="WrongPassw0rd").get_json()
        assert a == b

    def test_unknown_email_still_burns_a_hash_check(self, client, user, monkeypatch):
        calls = []
        monkeypatch.setattr(auth_service, "_burn_password_check", lambda pw: calls.append(pw))
        do_login(client, email="nobody@example.com")
        assert len(calls) == 1
        do_login(client)  # known email: real check, no dummy check
        assert len(calls) == 1

    def test_inactive_account_is_rejected(self, client, app):
        make_user(is_active=False)
        resp = do_login(client)
        assert_error(resp, 403, "account_inactive")
        assert "access_token" not in resp.get_json()

    def test_inactive_account_status_not_revealed_without_password(self, client, app):
        make_user(is_active=False)
        assert_error(do_login(client, password="WrongPassw0rd"), 401, "invalid_credentials")

    def test_legacy_mixed_case_input_matches_lowercase_storage(self, client, app):
        make_user(email="mixed@example.com")
        assert do_login(client, email="Mixed@Example.com").status_code == 200

    @pytest.mark.parametrize("body", [{}, {"email": "a@b.co"}, {"password": PASSWORD},
                                      {"email": "", "password": PASSWORD},
                                      {"email": "a@b.co", "password": ""},
                                      {"email": 5, "password": PASSWORD},
                                      {"email": "a@b.co", "password": None},
                                      {"email": "a@b.co", "password": "x" * 129}])
    def test_validation_errors(self, client, user, body):
        resp = client.post(LOGIN, json=body)
        assert_error(resp, 422, "validation_error")
        assert resp.get_json()["error"]["details"]

    def test_unknown_fields_rejected(self, client, user):
        resp = client.post(LOGIN, json={"email": "user@example.com", "password": PASSWORD, "role": "admin"})
        assert_error(resp, 422, "validation_error")
        assert "role" in resp.get_json()["error"]["details"]

    @pytest.mark.parametrize("kwargs", [{}, {"data": "not json", "content_type": "application/json"},
                                        {"json": ["a", "b"]}])
    def test_invalid_json(self, client, kwargs):
        assert_error(client.post(LOGIN, **kwargs), 400, "invalid_json")

    def test_wrong_method(self, client):
        assert_error(client.get(LOGIN), 405, "method_not_allowed")


# ---------------------------------------------------------------- refresh

class TestRefresh:
    def test_success(self, client, user, tokens, probe):
        resp = client.post(REFRESH, headers=bearer(tokens["refresh_token"]))
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["token_type"] == "Bearer"
        assert set(body) == {"access_token", "token_type"}  # no new refresh token, no user data
        new_access = body["access_token"]
        claims = decode_token(new_access)
        assert claims["type"] == "access" and claims["sub"] == str(user.id)
        assert new_access != tokens["access_token"]
        # the new token really works
        assert client.get(probe, headers=bearer(new_access)).status_code == 200

    def test_refresh_token_stays_usable(self, client, user, tokens):
        for _ in range(2):
            assert client.post(REFRESH, headers=bearer(tokens["refresh_token"])).status_code == 200

    def test_missing_token(self, client):
        assert_error(client.post(REFRESH), 401, "authorization_required")

    def test_garbage_token(self, client):
        assert_error(client.post(REFRESH, headers=bearer("not.a.jwt")), 401, "invalid_token")

    def test_tampered_signature(self, client, tokens):
        tok = tokens["refresh_token"]
        bad = tok[:-6] + ("AAAAAA" if tok[-6:] != "AAAAAA" else "BBBBBB")
        assert_error(client.post(REFRESH, headers=bearer(bad)), 401, "invalid_token")

    def test_token_signed_with_other_key(self, client, user, app):
        app.config["JWT_SECRET_KEY"] = "some-other-secret-key-0000000000000000"
        forged = create_refresh_token(identity=str(user.id))
        app.config["JWT_SECRET_KEY"] = "test-jwt-secret-key-not-for-production-00"
        assert_error(client.post(REFRESH, headers=bearer(forged)), 401, "invalid_token")

    def test_access_token_is_not_accepted(self, client, tokens):
        assert_error(client.post(REFRESH, headers=bearer(tokens["access_token"])), 401, "invalid_token")

    def test_expired_refresh_token(self, client, user):
        expired = create_refresh_token(identity=str(user.id), expires_delta=timedelta(seconds=-10))
        assert_error(client.post(REFRESH, headers=bearer(expired)), 401, "token_expired")

    def test_revoked_refresh_token(self, client, user, tokens):
        auth_service.revoke_token(decode_token(tokens["refresh_token"]))
        assert_error(client.post(REFRESH, headers=bearer(tokens["refresh_token"])), 401, "token_revoked")

    def test_inactive_user_cannot_refresh(self, client, user, tokens):
        user.is_active = False
        db.session.commit()
        assert_error(client.post(REFRESH, headers=bearer(tokens["refresh_token"])), 403, "account_inactive")

    def test_deleted_user_cannot_refresh(self, client, user, tokens):
        db.session.delete(user)
        db.session.commit()
        assert_error(client.post(REFRESH, headers=bearer(tokens["refresh_token"])), 401, "user_not_found")

    def test_wrong_method(self, client):
        assert_error(client.get(REFRESH), 405, "method_not_allowed")


# ---------------------------------------------------------------- logout & revocation

class TestLogout:
    def test_logout_revokes_current_access_token(self, client, user, tokens, probe):
        headers = bearer(tokens["access_token"])
        assert client.get(probe, headers=headers).status_code == 200

        resp = client.delete(LOGOUT, headers=headers)
        assert resp.status_code == 200
        assert resp.get_json() == {"message": "Logged out."}

        jti = decode_token(tokens["access_token"])["jti"]
        row = db.session.scalar(select(TokenBlocklist).where(TokenBlocklist.jti == jti))
        assert row is not None and row.token_type == "access" and row.user_id == user.id

    def test_reuse_of_revoked_token_is_rejected(self, client, user, tokens, probe):
        headers = bearer(tokens["access_token"])
        assert client.delete(LOGOUT, headers=headers).status_code == 200
        assert_error(client.get(probe, headers=headers), 401, "token_revoked")
        assert_error(client.delete(LOGOUT, headers=headers), 401, "token_revoked")  # second logout

    def test_revocation_is_per_token(self, client, user, tokens, probe):
        second = do_login(client).get_json()
        client.delete(LOGOUT, headers=bearer(tokens["access_token"]))
        assert client.get(probe, headers=bearer(second["access_token"])).status_code == 200

    def test_revoked_token_cannot_be_used_after_a_refresh(self, client, user, tokens, probe):
        client.delete(LOGOUT, headers=bearer(tokens["access_token"]))
        new = client.post(REFRESH, headers=bearer(tokens["refresh_token"])).get_json()["access_token"]
        assert client.get(probe, headers=bearer(new)).status_code == 200
        assert_error(client.get(probe, headers=bearer(tokens["access_token"])), 401, "token_revoked")

    def test_requires_authentication(self, client):
        assert_error(client.delete(LOGOUT), 401, "authorization_required")

    def test_refresh_token_cannot_log_out(self, client, tokens):
        assert_error(client.delete(LOGOUT, headers=bearer(tokens["refresh_token"])), 401, "invalid_token")

    def test_expired_token(self, client, user):
        expired = create_access_token(identity=str(user.id), expires_delta=timedelta(seconds=-10))
        assert_error(client.delete(LOGOUT, headers=bearer(expired)), 401, "token_expired")

    def test_wrong_method(self, client, tokens):
        assert_error(client.post(LOGOUT, headers=bearer(tokens["access_token"])), 405, "method_not_allowed")

    def test_revoke_token_is_idempotent(self, user, tokens):
        payload = decode_token(tokens["access_token"])
        auth_service.revoke_token(payload)
        auth_service.revoke_token(payload)  # unique-constraint race path: no exception, session usable
        count = db.session.scalar(select(db.func.count()).select_from(TokenBlocklist))
        assert count == 1

    def test_purge_removes_only_expired_rows(self, user):
        now = datetime.now(timezone.utc)
        db.session.add_all([
            TokenBlocklist(jti="a" * 36, token_type="access", user_id=user.id, expires_at=now - timedelta(days=1)),
            TokenBlocklist(jti="b" * 36, token_type="access", user_id=user.id, expires_at=now + timedelta(days=1)),
        ])
        db.session.commit()
        assert auth_service.purge_expired_tokens() == 1
        remaining = db.session.scalars(select(TokenBlocklist.jti)).all()
        assert remaining == ["b" * 36]


# ---------------------------------------------------------------- DB-backed checks on protected requests

class TestProtectedAccess:
    def test_active_user_allowed(self, client, user, tokens, probe):
        resp = client.get(probe, headers=bearer(tokens["access_token"]))
        assert resp.status_code == 200
        assert resp.get_json() == {"id": user.id, "role": "investor"}

    def test_missing_and_invalid_tokens(self, client, probe):
        assert_error(client.get(probe), 401, "authorization_required")
        assert_error(client.get(probe, headers=bearer("garbage")), 401, "invalid_token")
        # a non-Bearer scheme is treated as "no usable credentials"
        assert_error(client.get(probe, headers={"Authorization": "Token abc"}), 401, "authorization_required")

    def test_refresh_token_rejected_on_protected_route(self, client, tokens, probe):
        assert_error(client.get(probe, headers=bearer(tokens["refresh_token"])), 401, "invalid_token")

    def test_user_deactivated_after_login_is_blocked_immediately(self, client, user, tokens, probe):
        headers = bearer(tokens["access_token"])
        assert client.get(probe, headers=headers).status_code == 200
        user.is_active = False
        db.session.commit()
        assert_error(client.get(probe, headers=headers), 403, "account_inactive")
        assert_error(client.delete(LOGOUT, headers=headers), 403, "account_inactive")

    def test_reactivated_user_regains_access_with_same_token(self, client, user, tokens, probe):
        """Proves the status comes from the DB each time, not from anything cached or in the token."""
        headers = bearer(tokens["access_token"])
        user.is_active = False
        db.session.commit()
        assert client.get(probe, headers=headers).status_code == 403
        user.is_active = True
        db.session.commit()
        assert client.get(probe, headers=headers).status_code == 200

    def test_deleted_user_is_blocked(self, client, user, tokens, probe):
        headers = bearer(tokens["access_token"])
        db.session.delete(user)
        db.session.commit()
        assert_error(client.get(probe, headers=headers), 401, "user_not_found")
        assert_error(client.delete(LOGOUT, headers=headers), 401, "user_not_found")

    def test_deleted_user_cannot_log_in(self, client, user):
        db.session.delete(user)
        db.session.commit()
        assert_error(do_login(client), 401, "invalid_credentials")

    def test_role_comes_from_db_not_from_claims(self, client, user, probe):
        forged = create_access_token(identity=str(user.id), additional_claims={"role": "admin", "is_active": True})
        resp = client.get(probe, headers=bearer(forged))
        assert resp.status_code == 200
        assert resp.get_json()["role"] == "investor"

    def test_role_change_takes_effect_on_existing_token(self, client, user, tokens, probe):
        headers = bearer(tokens["access_token"])
        user.role = Role.OWNER
        db.session.commit()
        assert client.get(probe, headers=headers).get_json()["role"] == "owner"

    def test_is_active_claim_cannot_override_db(self, client, app, probe):
        inactive = make_user(email="off@example.com", is_active=False)
        forged = create_access_token(identity=str(inactive.id), additional_claims={"is_active": True})
        assert_error(client.get(probe, headers=bearer(forged)), 403, "account_inactive")

    @pytest.mark.parametrize("sub", ["999999", "abc", ""])
    def test_token_for_nonexistent_or_malformed_subject(self, client, app, probe, sub):
        tok = create_access_token(identity=sub)
        assert_error(client.get(probe, headers=bearer(tok)), 401, "user_not_found")

    def test_deleting_user_removes_their_blocklist_rows(self, client, user, tokens):
        client.delete(LOGOUT, headers=bearer(tokens["access_token"]))
        assert db.session.scalar(select(db.func.count()).select_from(TokenBlocklist)) == 1
        db.session.delete(user)
        db.session.commit()
        assert db.session.scalar(select(db.func.count()).select_from(TokenBlocklist)) == 0


# ---------------------------------------------------------------- end to end

def test_register_login_refresh_logout_flow(client, app, probe):
    reg = client.post("/api/v1/auth/register/owner",
                      json={"email": "Flow@Example.com", "password": PASSWORD, "full_name": "Flow Owner"})
    assert reg.status_code == 201
    login = client.post(LOGIN, json={"email": "flow@example.com", "password": PASSWORD}).get_json()
    assert login["user"]["role"] == "owner"
    access = client.post(REFRESH, headers=bearer(login["refresh_token"])).get_json()["access_token"]
    assert client.get(probe, headers=bearer(access)).status_code == 200
    assert client.delete(LOGOUT, headers=bearer(access)).status_code == 200
    assert client.get(probe, headers=bearer(access)).status_code == 401


class TestTokenWithoutJti:
    @pytest.mark.parametrize(
        "token_type,path,method",
        [
            ("access", "/api/v1/users/me", "get"),
            ("refresh", "/api/v1/auth/refresh", "post"),
        ],
    )
    def test_token_without_jti_is_rejected(
        self, app, client, token_type, path, method
    ):
        import time
        import jwt as pyjwt
        from helpers import assert_error, bearer, make_user

        user = make_user()
        now = int(time.time())

        token = pyjwt.encode(
            {
                "sub": str(user.id),
                "type": token_type,
                "iat": now,
                "nbf": now,
                "exp": now + 300,
            },
            app.config["JWT_SECRET_KEY"],
            algorithm="HS256",
        )

        resp = getattr(client, method)(path, headers=bearer(token))
        assert_error(resp, 401, "token_revoked")
