# app/schemas/public.py
"""Query-string validation for the public investors and projects listings.

Unknown fields are rejected so a client can never smuggle an admin-only filter
(e.g. status, owner_id, role) into a public listing."""
from decimal import Decimal

from marshmallow import RAISE, Schema, fields, validate

from ..models import ProjectStage
from ..utils.pagination import DEFAULT_PER_PAGE, MAX_PER_PAGE
from .auth import MAX_MONEY, Text

# ------------------------------------------------------------------ investors

INVESTOR_SORTS = {
    "newest": (True, None),             # created_at DESC, id DESC
    "oldest": (False, None),            # created_at ASC,  id ASC
    "budget_asc": (False, "budget_min"),
    "budget_desc": (True, "budget_max"),
}


class InvestorListQuerySchema(Schema):
    class Meta:
        unknown = RAISE

    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=1_000_000))
    per_page = fields.Integer(load_default=DEFAULT_PER_PAGE, validate=validate.Range(min=1, max=MAX_PER_PAGE))
    q = Text(load_default=None, validate=validate.Length(max=100))
    sector = Text(load_default=None, validate=validate.Length(max=80))
    location = Text(load_default=None, validate=validate.Length(max=150))
    budget_min = fields.Decimal(load_default=None, allow_none=True, places=2,
                                validate=validate.Range(min=Decimal(0), max=MAX_MONEY))
    budget_max = fields.Decimal(load_default=None, allow_none=True, places=2,
                                validate=validate.Range(min=Decimal(0), max=MAX_MONEY))
    sort = fields.String(load_default="newest", validate=validate.OneOf(sorted(INVESTOR_SORTS)))


# ------------------------------------------------------------------ projects

PROJECT_SORTS = {
    "newest": (True, None),             # created_at DESC, id DESC
    "oldest": (False, None),            # created_at ASC,  id ASC
    "amount_asc": (False, "amount_required"),
    "amount_desc": (True, "amount_required"),
}


class ProjectListQuerySchema(Schema):
    class Meta:
        unknown = RAISE

    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=1_000_000))
    per_page = fields.Integer(load_default=DEFAULT_PER_PAGE, validate=validate.Range(min=1, max=MAX_PER_PAGE))
    q = Text(load_default=None, validate=validate.Length(max=100))
    category = Text(load_default=None, validate=validate.Length(max=80))
    stage = fields.String(load_default=None, validate=validate.OneOf(ProjectStage.ALL))
    location = Text(load_default=None, validate=validate.Length(max=150))
    amount_min = fields.Decimal(load_default=None, allow_none=True, places=2,
                                validate=validate.Range(min=Decimal(0), max=MAX_MONEY))
    amount_max = fields.Decimal(load_default=None, allow_none=True, places=2,
                                validate=validate.Range(min=Decimal(0), max=MAX_MONEY))
    sort = fields.String(load_default="newest", validate=validate.OneOf(sorted(PROJECT_SORTS)))