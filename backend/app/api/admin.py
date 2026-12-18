from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user
from marshmallow import ValidationError

from ..schemas.admin import UserListQuerySchema
from ..schemas.project import _ProjectBase  # not used for input here; kept for future
from ..schemas.user import user_to_dict
from ..services.projects import (
    admin_list_projects, approve_project, reject_project,
)
from ..services.users import get_user_or_404, list_users, set_user_active
from ..utils.auth import role_required
from ..utils.errors import ApiError
from ..utils.pagination import DEFAULT_PER_PAGE, MAX_PER_PAGE, pagination_meta

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# ------------------------------------------------------------------ users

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


# ------------------------------------------------------------------ projects

def _project_admin_to_dict(project) -> dict:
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
        "owner": {"id": project.owner.id, "full_name": project.owner.full_name},
        "status": project.status,
        "rejection_reason": project.rejection_reason,
        "created_at": project.created_at.isoformat() if project.created_at else None,
    }


@admin_bp.get("/projects")
@role_required("admin")
def admin_projects_list():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", DEFAULT_PER_PAGE, type=int)
    if page < 1 or not (1 <= per_page <= MAX_PER_PAGE):
        raise ApiError("Validation failed.", 422, "validation_error",
                       {"page": ["page must be >= 1 and per_page between 1 and 100."]})
    status = request.args.get("status") or None
    if status and status not in ("pending", "approved", "rejected", "hidden"):
        raise ApiError("Validation failed.", 422, "validation_error",
                       {"status": ["Unknown status."]})
    category = request.args.get("category") or None
    stage = request.args.get("stage") or None
    q = request.args.get("q") or None

    rows, total = admin_list_projects(
        page=page, per_page=per_page, status=status, category=category, stage=stage, q=q,
    )
    return jsonify(
        projects=[_project_admin_to_dict(p) for p in rows],
        pagination=pagination_meta(page, per_page, total),
    ), 200


@admin_bp.get("/projects/<int:project_id>")
@role_required("admin")
def admin_project_detail(project_id):
    from ..services.projects import _get_project_for_moderation
    project = _get_project_for_moderation(project_id)
    return jsonify(project=_project_admin_to_dict(project)), 200


@admin_bp.post("/projects/<int:project_id>/approve")
@role_required("admin")
def admin_project_approve(project_id):
    project = approve_project(current_user, project_id)
    return jsonify(project=_project_admin_to_dict(project)), 200


@admin_bp.post("/projects/<int:project_id>/reject")
@role_required("admin")
def admin_project_reject(project_id):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be a JSON object.", 400, "invalid_json")
    reason = payload.get("reason") or payload.get("rejection_reason")
    project = reject_project(current_user, project_id, reason)
    return jsonify(project=_project_admin_to_dict(project)), 200