"""Query-string validation for the admin user list."""
from marshmallow import RAISE, Schema, fields, validate

from ..models import Role
from ..utils.pagination import DEFAULT_PER_PAGE, MAX_PER_PAGE
from .auth import Text

SORT_FIELDS = {"id": "id", "created_at": "created_at", "full_name": "full_name", "email": "email"}


class UserListQuerySchema(Schema):
    class Meta:
        unknown = RAISE

    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=1_000_000))
    per_page = fields.Integer(load_default=DEFAULT_PER_PAGE, validate=validate.Range(min=1, max=MAX_PER_PAGE))
    q = Text(load_default=None, validate=validate.Length(max=100))
    role = fields.String(load_default=None, validate=validate.OneOf(Role.ALL))
    is_active = fields.Boolean(load_default=None)
    sort = fields.String(
        load_default="-created_at",
        validate=validate.OneOf(sorted(SORT_FIELDS) + ["-" + f for f in sorted(SORT_FIELDS)]),
    )
