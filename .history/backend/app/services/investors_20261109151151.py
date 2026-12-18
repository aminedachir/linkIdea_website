# app/services/investors.py
"""Public investor listing and detail.

Active investors only, in every code path. Detail returns 404 (never 403) for
inactive / non-investor / missing, so a caller cannot tell the cases apart."""
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import Category, InvestorProfile, Investor_sectors if False else None  # placeholder, see below