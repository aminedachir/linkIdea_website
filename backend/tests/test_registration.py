import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import InvestorProfile, OwnerProfile, User
from app.services import registration
from app.utils.phone import normalize_phone

INVESTOR_URL = "/api/v1/auth/register/investor"
OWNER_URL = "/api/v1/auth/register/owner"
PASSWORD = "Str0ng-Passphrase"


def payload(**over):
    data = {"email": "Amine@Example.com", "password": PASSWORD, "full_name": "Amine Benali", "phone": "0550 12 34 56"}
    data.update(over)
    return {k: v for k, v in data.items() if v is not None or k in over}


# ---------- success ----------

def test_register_investor_success(client):
    r = client.post(INVESTOR_URL, json=payload(title="Angel investor", location="Oran",
                                               budget_min="1000", budget_max="50000.50"))
    assert r.status_code == 201
    user = r.get_json()["user"]
    assert user["email"] == "amine@example.com"          # normalized to lowercase
    assert user["phone"] == "+213550123456"              # normalized to E.164
    assert user["role"] == "investor" and user["is_active"] is True
    assert user["profile"]["title"] == "Angel investor"
    assert user["profile"]["budget_max"] == "50000.50"
    assert "password" not in user and "password_hash" not in user
    assert "access_token" not in r.get_json() and "refresh_token" not in r.get_json()  # tokens: Step 4

    db_user = db.session.get(User, user["id"])
    assert db_user.investor_profile is not None and db_user.owner_profile is None
    assert db.session.get(InvestorProfile, user["id"]).location == "Oran"


def test_register_owner_success(client):
    r = client.post(OWNER_URL, json=payload(email="owner@example.com", phone=None, location="Algiers"))
    assert r.status_code == 201
    user = r.get_json()["user"]
    assert user["role"] == "owner" and user["phone"] is None
    assert user["profile"]["location"] == "Algiers"
    db_user = db.session.get(User, user["id"])
    assert db_user.owner_profile is not None and db_user.investor_profile is None
    assert db.session.get(OwnerProfile, user["id"]) is not None


def test_phone_is_optional_and_multiple_users_without_phone_allowed(client):
    assert client.post(OWNER_URL, json=payload(email="a@example.com", phone=None)).status_code == 201
    assert client.post(OWNER_URL, json=payload(email="b@example.com", phone=None)).status_code == 201


def test_surrounding_whitespace_is_trimmed(client):
    r = client.post(INVESTOR_URL, json=payload(full_name="  Amine Benali  ", location="   "))
    assert r.status_code == 201
    assert r.get_json()["user"]["full_name"] == "Amine Benali"
    assert r.get_json()["user"]["profile"]["location"] is None


# ---------- password hashing ----------

def test_password_is_hashed_in_database(client):
    r = client.post(INVESTOR_URL, json=payload())
    user = db.session.get(User, r.get_json()["user"]["id"])
    assert user.password_hash != PASSWORD and PASSWORD not in user.password_hash
    assert user.password_hash.startswith(("scrypt:", "pbkdf2:"))
    assert user.check_password(PASSWORD) and not user.check_password("wrong-Password1")


def test_same_password_produces_different_hashes(client):
    a = client.post(INVESTOR_URL, json=payload(email="a@example.com", phone=None)).get_json()["user"]["id"]
    b = client.post(INVESTOR_URL, json=payload(email="b@example.com", phone=None)).get_json()["user"]["id"]
    assert db.session.get(User, a).password_hash != db.session.get(User, b).password_hash


# ---------- uniqueness ----------

@pytest.mark.parametrize("url_first,url_second", [(INVESTOR_URL, INVESTOR_URL), (INVESTOR_URL, OWNER_URL), (OWNER_URL, INVESTOR_URL)])
def test_duplicate_email_rejected_case_insensitively(client, url_first, url_second):
    assert client.post(url_first, json=payload(phone=None)).status_code == 201
    r = client.post(url_second, json=payload(email="AMINE@EXAMPLE.COM", phone=None))
    assert r.status_code == 409
    assert r.get_json()["error"]["code"] == "conflict"
    assert "email" in r.get_json()["error"]["details"]
    assert User.query.count() == 1


@pytest.mark.parametrize("second_phone", ["0550123456", "+213 550 12 34 56", "00213550123456", "213550123456"])
def test_duplicate_phone_rejected_in_any_format(client, second_phone):
    assert client.post(INVESTOR_URL, json=payload(email="a@example.com", phone="0550 12 34 56")).status_code == 201
    r = client.post(OWNER_URL, json=payload(email="b@example.com", phone=second_phone))
    assert r.status_code == 409
    assert "phone" in r.get_json()["error"]["details"]
    assert User.query.count() == 1


def test_duplicate_email_and_phone_reports_both(client):
    client.post(INVESTOR_URL, json=payload())
    r = client.post(OWNER_URL, json=payload())
    assert r.status_code == 409
    assert set(r.get_json()["error"]["details"]) == {"email", "phone"}


def test_race_condition_is_caught_by_database_constraint(client, monkeypatch):
    client.post(INVESTOR_URL, json=payload())
    monkeypatch.setattr(registration, "_find_conflicts", lambda email, phone: {})  # simulate lost race
    r = client.post(OWNER_URL, json=payload(phone="0661 00 00 00"))
    assert r.status_code == 409
    assert "email" in r.get_json()["error"]["details"]
    assert User.query.count() == 1  # rolled back, session still usable
    assert client.post(OWNER_URL, json=payload(email="fresh@example.com", phone=None)).status_code == 201


# ---------- invalid data ----------

INVALID = [
    ("missing_email", {"email": None}, "email"),
    ("bad_email", {"email": "not-an-email"}, "email"),
    ("missing_password", {"password": None}, "password"),
    ("short_password", {"password": "Ab1"}, "password"),
    ("password_no_digit", {"password": "NoDigitsHere"}, "password"),
    ("password_no_letter", {"password": "123456789"}, "password"),
    ("password_too_long", {"password": "a1" * 100}, "password"),
    ("password_not_string", {"password": 12345678}, "password"),
    ("missing_name", {"full_name": None}, "full_name"),
    ("short_name", {"full_name": "A"}, "full_name"),
    ("blank_name", {"full_name": "   "}, "full_name"),
    ("bad_phone", {"phone": "12345"}, "phone"),
    ("bad_dz_phone", {"phone": "0150123456"}, "phone"),
    ("letters_phone", {"phone": "05501abc56"}, "phone"),
    ("role_injection", {"role": "admin"}, "role"),
    ("is_active_injection", {"is_active": False}, "is_active"),
]


@pytest.mark.parametrize("name,over,field", INVALID, ids=[i[0] for i in INVALID])
def test_invalid_input_rejected(client, name, over, field):
    body = {"email": "x@example.com", "password": PASSWORD, "full_name": "Test User"}
    for k, v in over.items():
        if v is None:
            body.pop(k, None)
        else:
            body[k] = v
    for url in (INVESTOR_URL, OWNER_URL):
        r = client.post(url, json=body)
        assert r.status_code == 422, (url, r.get_json())
        assert r.get_json()["error"]["code"] == "validation_error"
        assert field in r.get_json()["error"]["details"]
    assert User.query.count() == 0


@pytest.mark.parametrize("over,field", [
    ({"budget_min": "500", "budget_max": "100"}, "budget_max"),
    ({"budget_min": "-5"}, "budget_min"),
    ({"budget_min": "abc"}, "budget_min"),
    ({"budget_max": "1e20"}, "budget_max"),
    ({"title": "x" * 151}, "title"),
])
def test_invalid_investor_fields(client, over, field):
    r = client.post(INVESTOR_URL, json=payload(phone=None, **over))
    assert r.status_code == 422 and field in r.get_json()["error"]["details"]


def test_investor_only_fields_rejected_on_owner_endpoint(client):
    r = client.post(OWNER_URL, json=payload(budget_min="100"))
    assert r.status_code == 422 and "budget_min" in r.get_json()["error"]["details"]


@pytest.mark.parametrize("kwargs", [
    {"data": "not json", "content_type": "application/json"},
    {"data": "[1, 2]", "content_type": "application/json"},
    {"data": "email=a@b.com", "content_type": "application/x-www-form-urlencoded"},
    {},
])
def test_malformed_body_returns_400(client, kwargs):
    r = client.post(INVESTOR_URL, **kwargs)
    assert r.status_code == 400 and r.get_json()["error"]["code"] == "invalid_json"


def test_admin_cannot_be_registered_publicly(client):
    assert client.post("/api/v1/auth/register/admin", json=payload()).status_code == 404
    assert client.post(INVESTOR_URL, json=payload(role="admin")).status_code == 422
    assert User.query.count() == 0


def test_get_not_allowed(client):
    r = client.get(INVESTOR_URL)
    assert r.status_code == 405 and r.get_json()["error"]["code"] == "method_not_allowed"


# ---------- transaction handling ----------

def test_unexpected_failure_rolls_back_and_returns_json_500(client, monkeypatch):
    def boom():
        raise SQLAlchemyError("simulated failure during commit")
    monkeypatch.setattr(db.session, "commit", boom)
    r = client.post(INVESTOR_URL, json=payload())
    assert r.status_code == 500 and r.get_json()["error"]["code"] == "server_error"
    assert "simulated" not in r.get_data(as_text=True)  # internals are not leaked
    monkeypatch.undo()
    assert User.query.count() == 0 and InvestorProfile.query.count() == 0
    assert client.post(INVESTOR_URL, json=payload()).status_code == 201  # session recovered


# ---------- phone normalization (unit) ----------

@pytest.mark.parametrize("raw,expected", [
    ("0550 12 34 56", "+213550123456"), ("05-50-12-34-56", "+213550123456"),
    ("+213550123456", "+213550123456"), ("00213550123456", "+213550123456"),
    ("213550123456", "+213550123456"), ("023 45 67 89", "+21323456789"), ("021 23 45 67", "+21321234567"),
    ("+33 6 12 34 56 78", "+33612345678"),
])
def test_normalize_phone_valid(raw, expected):
    assert normalize_phone(raw) == expected


@pytest.mark.parametrize("raw", ["", "123", "abc", "0150123456", "+2135501234", "+0123456789", "+1234567890123456", "055012345", "0234567890"])
def test_normalize_phone_invalid(raw):
    with pytest.raises(ValueError):
        normalize_phone(raw)
