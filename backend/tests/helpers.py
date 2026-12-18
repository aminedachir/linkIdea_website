"""Shared helpers for Step 5 tests (test_auth.py keeps its own copies; Step 4 tests are untouched)."""
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import InvestorProfile, OwnerProfile, Role, User

PASSWORD = "Passw0rd1"
_PASSWORD_HASH = generate_password_hash(PASSWORD)  # hashed once: scrypt is deliberately slow
LOGIN = "/api/v1/auth/login"
REFRESH = "/api/v1/auth/refresh"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/users/me"
ADMIN_USERS = "/api/v1/admin/users"


def make_user(email="user@example.com", role=Role.INVESTOR, is_active=True, full_name="Test User", phone=None):
    user = User(email=email, full_name=full_name, role=role, is_active=is_active, phone=phone)
    user.password_hash = _PASSWORD_HASH
    if role == Role.INVESTOR:
        user.investor_profile = InvestorProfile()
    elif role == Role.OWNER:
        user.owner_profile = OwnerProfile()
    db.session.add(user)
    db.session.commit()
    return user


def login(client, email, password=PASSWORD):
    resp = client.post(LOGIN, json={"email": email, "password": password})
    assert resp.status_code == 200, resp.get_json()
    return resp.get_json()


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def auth_headers(client, email):
    return bearer(login(client, email)["access_token"])


def assert_error(resp, status, code):
    assert resp.status_code == status, resp.get_json()
    body = resp.get_json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str) and body["error"]["message"]
    return body["error"]
