from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user, verify_jwt_in_request
from marshmallow import ValidationError

from ..schemas.listing import project_detail_to_dict, project_public_to_dict
from ..schemas.public import ProjectListQuerySchema
from ..schemas.project import ProjectCreateSchema, ProjectUpdateSchema
from ..services.projects import (
    create_project, delete_own_project, get_project_for_viewer, list_own_projects,
    list_public_projects, update_own_project,
)
from ..utils.auth import role_required
from ..utils.errors import ApiError
from ..utils.pagination import DEFAULT_PER_PAGE, MAX_PER_PAGE, pagination_meta

projects_bp = Blueprint("projects", __name__, url_prefix="/projects")


@projects_bp.get("")
def list_public_projects_endpoint():
    try:
        params = ProjectListQuerySchema().load(request.args.to_dict(flat=True))
    except ValidationError as err:
        raise ApiError("Validation failed.", 422, "validation_error", err.messages)
    projects, total = list_public_projects(**params)
    return jsonify(
        projects=[project_public_to_dict(p) for p in projects],
        pagination=pagination_meta(params["page"], params["per_page"], total),
    ), 200


# NOTE: /mine must be declared BEFORE /<int:project_id>, otherwise Flask's
# converter would try to bind "mine" as an int and 404.
@projects_bp.get("/mine")
@role_required("owner")
def list_own_projects_endpoint():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", DEFAULT_PER_PAGE, type=int)
    if page < 1 or not (1 <= per_page <= MAX_PER_PAGE):
        raise ApiError("Validation failed.", 422, "validation_error",
                       {"page": ["page must be >= 1 and per_page between 1 and 100."]})
    status = request.args.get("status") or None
    if status and status not in ("pending", "approved", "rejected", "hidden"):
        raise ApiError("Validation failed.", 422, "validation_error",
                       {"status": ["Unknown status."]})
    projects, total = list_own_projects(current_user, page=page, per_page=per_page, status=status)
    from ..schemas.listing import project_public_to_dict as _pub, _owner_public, _money
    from ..schemas.category import category_to_dict
    return jsonify(
        projects=[_own_project_to_dict(p) for p in projects],
        pagination=pagination_meta(page, per_page, total),
    ), 200


def _own_project_to_dict(project) -> dict:
    from ..schemas.category import category_to_dict
    return {
        "id": project.id,
        "title": project.title,
        "summary": project.summary,
        "description": project.description,
        "stage": project.stage,
        "amount_required": str(project.amount_required) if project.amount_required is not None else None,
        "expected_value": str(project.expected_value) if project.expected_value is not None else None,
        "location": project.location,
        "business_model": project.business_model,
        "category": category_to_dict(project.category),
        "status": project.status,
        "rejection_reason": project.rejection_reason,
        "created_at": project.created_at.isoformat() if project.created_at else None,
    }


@projects_bp.post("")
@role_required("owner")
def create_project_endpoint():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be a JSON object.", 400, "invalid_json")
    try:
        data = ProjectCreateSchema().load(payload)
    except ValidationError as err:
        raise ApiError("Validation failed.", 422, "validation_error", err.messages)
    project = create_project(current_user, data)
    return jsonify(project=_own_project_to_dict(project)), 201


@projects_bp.patch("/<int:project_id>")
@role_required("owner")
def update_project_endpoint(project_id):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be a JSON object.", 400, "invalid_json")
    try:
        data = ProjectUpdateSchema().load(payload)
    except ValidationError as err:
        raise ApiError("Validation failed.", 422, "validation_error", err.messages)
    project = update_own_project(current_user, project_id, data)
    return jsonify(project=_own_project_to_dict(project)), 200


@projects_bp.delete("/<int:project_id>")
@role_required("owner")
def delete_project_endpoint(project_id):
    delete_own_project(current_user, project_id)
    return jsonify(message="Project deleted."), 200


@projects_bp.get("/<int:project_id>")
def get_public_project(project_id):
    viewer = None
    try:
        verify_jwt_in_request(optional=True)
        viewer = current_user._get_current_object()  # unwrap LocalProxy
    except Exception:
        viewer = None

    project, show_status, show_rejection = get_project_for_viewer(project_id, viewer)
    return jsonify(project=project_detail_to_dict(
        project, show_status=show_status, show_rejection=show_rejection,
    )), 200