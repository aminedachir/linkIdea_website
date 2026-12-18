"""Input validation for contact requests."""
from marshmallow import RAISE, Schema, fields, validate

from .auth import Text


class ContactCreateSchema(Schema):
    class Meta:
        unknown = RAISE

    recipient_id = fields.Integer(required=True, validate=validate.Range(min=1))
    project_id = fields.Integer(allow_none=True, validate=validate.Range(min=1))
    message = Text(required=True, validate=validate.Length(min=1, max=5000))