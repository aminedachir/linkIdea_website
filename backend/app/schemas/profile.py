"""Input validation for PATCH /users/me. The permitted fields are an explicit allow-list per role;
everything else (email, role, is_active, id, password, avatar_path, ...) is rejected as an unknown
field, so protected fields can never be changed through this endpoint."""
from decimal import Decimal

from marshmallow import RAISE, Schema, ValidationError, fields, post_load, validate, validates_schema

from ..models import Role
from .auth import MAX_MONEY, PhoneField, Text


class _UpdateBase(Schema):
    class Meta:
        unknown = RAISE

    full_name = Text(validate=validate.Length(min=2, max=150))  # required in the DB: no null/blank
    phone = PhoneField(allow_none=True)  # null or blank clears it

    @validates_schema
    def not_empty(self, data, **kwargs):
        if not data:
            raise ValidationError("At least one field must be provided.")

    @post_load
    def blank_to_none(self, data, **kwargs):
        return {k: (None if v == "" else v) for k, v in data.items()}


class AdminUpdateSchema(_UpdateBase):
    pass


class OwnerUpdateSchema(_UpdateBase):
    bio = Text(allow_none=True, validate=validate.Length(max=5000))
    location = Text(allow_none=True, validate=validate.Length(max=150))
    background = Text(allow_none=True, validate=validate.Length(max=5000))


class InvestorUpdateSchema(OwnerUpdateSchema):
    title = Text(allow_none=True, validate=validate.Length(max=150))
    budget_min = fields.Decimal(allow_none=True, places=2, validate=validate.Range(min=Decimal(0), max=MAX_MONEY))
    budget_max = fields.Decimal(allow_none=True, places=2, validate=validate.Range(min=Decimal(0), max=MAX_MONEY))


UPDATE_SCHEMAS = {
    Role.INVESTOR: InvestorUpdateSchema,
    Role.OWNER: OwnerUpdateSchema,
    Role.ADMIN: AdminUpdateSchema,
}

USER_FIELDS = ("full_name", "phone")  # live on users; every other permitted field lives on the profile
