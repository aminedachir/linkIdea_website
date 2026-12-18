from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user
from marshmallow import ValidationError

from ..schemas.profile import UPDATE_SCHEMAS
from ..schemas.user import user_to_dict
from ..services.users import update_own_profile
from ..utils.auth import auth_required
from ..utils.errors import ApiError

users_bp = Blueprint("users", __name__, url_prefix="/users")


@users_bp.get("/me")
@auth_required
def get_me():
    return jsonify(user=user_to_dict(current_user)), 200


@users_bp.patch("/me")
@auth_required
def update_me():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be a JSON object.", 400, "invalid_json")
    schema = UPDATE_SCHEMAS[current_user.role]()  # allow-list depends on the DB-backed role
    try:
        data = schema.load(payload)
    except ValidationError as err:
        raise ApiError("Validation failed.", 422, "validation_error", err.messages)
    user = update_own_profile(current_user, data)
    return jsonify(user=user_to_dict(user)), 200
