"""Input validation for registration. Unknown fields are rejected, so clients can never
supply role, is_active, id, etc."""
import re
from decimal import Decimal

from email_validator import EmailNotValidError, validate_email
from marshmallow import RAISE, Schema, ValidationError, fields, post_load, validate, validates_schema

from ..utils.phone import normalize_phone

MAX_MONEY = Decimal("999999999999.99")  # fits Numeric(14, 2)


class Text(fields.String):
    """String that is trimmed (validators see the trimmed value; blanks become None in post_load)."""

    def _deserialize(self, value, attr, data, **kwargs):
        return super()._deserialize(value, attr, data, **kwargs).strip()


class EmailField(fields.String):
    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs).strip()
        try:
            return validate_email(value, check_deliverability=False).normalized.lower()
        except EmailNotValidError:
            raise ValidationError("Enter a valid email address.")


class PhoneField(Text):
    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs)
        if not value:
            return None
        try:
            return normalize_phone(value)
        except ValueError as e:
            raise ValidationError(str(e))


def validate_password(value: str) -> None:
    if len(value) < 8:
        raise ValidationError("Password must be at least 8 characters.")
    if len(value) > 128:
        raise ValidationError("Password must be at most 128 characters.")
    if not re.search(r"[A-Za-z\u0600-\u06FF]", value) or not re.search(r"\d", value):
        raise ValidationError("Password must contain at least one letter and one digit.")


class RegisterBase(Schema):
    class Meta:
        unknown = RAISE

    email = EmailField(required=True)
    password = fields.String(required=True, validate=validate_password)  # never trimmed
    full_name = Text(required=True, validate=validate.Length(min=2, max=150))
    phone = PhoneField(load_default=None, allow_none=True)

    @post_load
    def blank_to_none(self, data, **kwargs):
        return {k: (None if v == "" else v) for k, v in data.items()}

    @validates_schema
    def password_not_email(self, data, **kwargs):
        if data.get("password") and data.get("email") and data["password"].lower() == data["email"]:
            raise ValidationError("Password must not be the same as the email.", "password")


class InvestorRegisterSchema(RegisterBase):
    title = Text(load_default=None, allow_none=True, validate=validate.Length(max=150))
    location = Text(load_default=None, allow_none=True, validate=validate.Length(max=150))
    budget_min = fields.Decimal(load_default=None, allow_none=True, places=2,
                                validate=validate.Range(min=Decimal(0), max=MAX_MONEY))
    budget_max = fields.Decimal(load_default=None, allow_none=True, places=2,
                                validate=validate.Range(min=Decimal(0), max=MAX_MONEY))

    @validates_schema
    def budget_range(self, data, **kwargs):
        lo, hi = data.get("budget_min"), data.get("budget_max")
        if lo is not None and hi is not None and hi < lo:
            raise ValidationError("budget_max must be greater than or equal to budget_min.", "budget_max")


class OwnerRegisterSchema(RegisterBase):
    location = Text(load_default=None, allow_none=True, validate=validate.Length(max=150))


class LoginSchema(Schema):
    """Login input. No password-policy checks here (policy applies when a password is set);
    the length cap just bounds the work done by the hash function."""

    class Meta:
        unknown = RAISE

    email = Text(required=True, validate=validate.Length(min=1, max=254))
    password = fields.String(required=True, validate=validate.Length(min=1, max=128))  # never trimmed
