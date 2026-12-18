from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user

from ..schemas.listing import project_public_to_dict
from ..services.saved import list_saved, save_project, unsave_project
from ..utils.auth import role_required
from ..utils.errors import ApiError
from ..utils.pagination import DEFAULT_PER_PAGE, MAX_PER_PAGE, pagination_meta

saved_bp = Blueprint("saved", __name__)


@saved_bp.get("/saved")
@role_required("investor")
def list_saved_endpoint():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", DEFAULT_PER_PAGE, type=int)
    if page < 1 or not (1 <= per_page <= MAX_PER_PAGE):
        raise ApiError("Validation failed.", 422, "validation_error",
                       {"page": ["page must be >= 1 and per_page between 1 and 100."]})
    projects, total = list_saved(current_user, page=page, per_page=per_page)
    return jsonify(
        projects=[project_public_to_dict(p) for p in projects],
        pagination=pagination_meta(page, per_page, total),
    ), 200


@saved_bp.post("/projects/<int:project_id>/save")
@role_required("investor")
def save_endpoint(project_id):
    save_project(current_user, project_id)
    return jsonify(saved=True), 200


@saved_bp.delete("/projects/<int:project_id>/save")
@role_required("investor")
def unsave_endpoint(project_id):
    unsave_project(current_user, project_id)
    return jsonify(saved=False), 200