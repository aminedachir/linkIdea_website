from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user, get_jwt
from marshmallow import ValidationError

from ..models import Role
from ..schemas.auth import InvestorRegisterSchema, LoginSchema, OwnerRegisterSchema
from ..schemas.user import user_to_dict
from ..services.auth import authenticate, issue_access_token, issue_tokens, revoke_token
from ..services.registration import register_user
from ..utils.auth import auth_required, refresh_required
from ..utils.errors import ApiError

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _register(role: str, schema):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be a JSON object.", 400, "invalid_json")
    try:
        data = schema.load(payload)
    except ValidationError as err:
        raise ApiError("Validation failed.", 422, "validation_error", err.messages)
    user = register_user(role, data)
    return jsonify(user=user_to_dict(user)), 201


@auth_bp.post("/register/investor")
def register_investor():
    return _register(Role.INVESTOR, InvestorRegisterSchema())


@auth_bp.post("/register/owner")
def register_owner():
    return _register(Role.OWNER, OwnerRegisterSchema())


@auth_bp.post("/login")
def login():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be a JSON object.", 400, "invalid_json")
    try:
        data = LoginSchema().load(payload)
    except ValidationError as err:
        raise ApiError("Validation failed.", 422, "validation_error", err.messages)
    user = authenticate(data["email"], data["password"])
    return jsonify(**issue_tokens(user), user=user_to_dict(user)), 200


@auth_bp.post("/refresh")
@refresh_required
def refresh():
    return jsonify(access_token=issue_access_token(current_user), token_type="Bearer"), 200


@auth_bp.delete("/logout")
@auth_required
def logout():
    revoke_token(get_jwt())
    return jsonify(message="Logged out."), 200
