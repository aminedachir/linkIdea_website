from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user
from marshmallow import ValidationError

from ..schemas.admin import UserListQuerySchema
from ..schemas.user import user_to_dict
from ..services.users import get_user_or_404, list_users, set_user_active
from ..utils.auth import role_required
from ..utils.errors import ApiError
from ..utils.pagination import pagination_meta

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.get("/users")
@role_required("admin")
def admin_list_users():
    try:
        params = UserListQuerySchema().load(request.args.to_dict(flat=True))
    except ValidationError as err:
        raise ApiError("Validation failed.", 422, "validation_error", err.messages)
    users, total = list_users(**params)
    return jsonify(
        users=[user_to_dict(u) for u in users],
        pagination=pagination_meta(params["page"], params["per_page"], total),
    ), 200


@admin_bp.get("/users/<int:user_id>")
@role_required("admin")
def admin_get_user(user_id):
    return jsonify(user=user_to_dict(get_user_or_404(user_id))), 200


@admin_bp.post("/users/<int:user_id>/activate")
@role_required("admin")
def admin_activate_user(user_id):
    return jsonify(user=user_to_dict(set_user_active(current_user, user_id, True))), 200


@admin_bp.post("/users/<int:user_id>/deactivate")
@role_required("admin")
def admin_deactivate_user(user_id):
    return jsonify(user=user_to_dict(set_user_active(current_user, user_id, False))), 200
