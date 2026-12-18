# app/api/investors.py
from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user, verify_jwt_in_request
from marshmallow import ValidationError

from ..schemas.listing import investor_public_to_dict
from ..schemas.public import InvestorListQuerySchema
from ..services.investors import get_public_investor_or_404, list_investors
from ..utils.errors import ApiError
from ..utils.pagination import pagination_meta

investors_bp = Blueprint("investors", __name__, url_prefix="/investors")


@investors_bp.get("")
def list_public_investors():
    try:
        params = InvestorListQuerySchema().load(request.args.to_dict(flat=True))
    except ValidationError as err:
        raise ApiError("Validation failed.", 422, "validation_error", err.messages)
    users, total = list_investors(**params)
    return jsonify(
        investors=[investor_public_to_dict(u) for u in users],
        pagination=pagination_meta(params["page"], params["per_page"], total),
    ), 200


@investors_bp.get("/<int:user_id>")
def get_public_investor(user_id):
    return jsonify(investor=investor_public_to_dict(get_public_investor_or_404(user_id))), 200