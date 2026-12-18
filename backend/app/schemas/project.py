"""Input validation for owner project create/update.

Unknown fields are rejected so a client can never set status, rejection_reason,
owner_id, or created_at directly. Both schemas use the same field set; the update
schema makes everything optional so a PATCH can be partial."""
from decimal import Decimal

from marshmallow import RAISE, Schema, fields, validate, validates_schema, ValidationError

from ..models import ProjectStage
from .auth import MAX_MONEY, Text


class _ProjectBase(Schema):
    class Meta:
        unknown = RAISE

    title = Text(validate=validate.Length(min=3, max=200))
    summary = Text(validate=validate.Length(min=10, max=500))
    description = Text(validate=validate.Length(min=20, max=20000))
    stage = fields.String(validate=validate.OneOf(ProjectStage.ALL))
    amount_required = fields.Decimal(places=2, validate=validate.Range(min=Decimal(0), max=MAX_MONEY))
    expected_value = fields.Decimal(allow_none=True, places=2,
                                    validate=validate.Range(min=Decimal(0), max=MAX_MONEY))
    location = Text(allow_none=True, validate=validate.Length(max=150))
    business_model = Text(allow_none=True, validate=validate.Length(max=5000))
    category_id = fields.Integer(validate=validate.Range(min=1))


class ProjectCreateSchema(_ProjectBase):
    title = Text(required=True, validate=validate.Length(min=3, max=200))
    summary = Text(required=True, validate=validate.Length(min=10, max=500))
    description = Text(required=True, validate=validate.Length(min=20, max=20000))
    stage = fields.String(required=True, validate=validate.OneOf(ProjectStage.ALL))
    amount_required = fields.Decimal(required=True, places=2,
                                     validate=validate.Range(min=Decimal(0), max=MAX_MONEY))
    category_id = fields.Integer(required=True, validate=validate.Range(min=1))


class ProjectUpdateSchema(_ProjectBase):
    @validates_schema
    def not_empty(self, data, **kwargs):
        if not data:
            raise ValidationError("At least one field must be provided.")