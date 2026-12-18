# app/api/projects.py
from flask import Blueprint, jsonify, request
from flask_jwt_extended import verify_jwt_in_request
from marshmallow import ValidationError

from ..schemas.listing import project_detail_to_dict, project_public_to_dict
from ..schemas.public import ProjectListQuerySchema
from ..services.projects import get_project_for_viewer, list_public_projects
from ..utils.errors import ApiError
from ..utils.pagination import pagination_meta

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


@projects_bp.get("/<int:project_id>")
def get_public_project(project_id):
    # Optional authentication: a guest must not be rejected, but a valid token
    # should be honored (owner sees own non-approved; admin sees any). An invalid
    # token is treated as a guest (no 401), matching "public endpoint" semantics.
    viewer = None
    try:
        verify_jwt_in_request(optional=True)
        from flask_jwt_extended import current_user
        viewer = current_user if current_user is not None else None
    except Exception:
        viewer = None

    project, show_status, show_rejection = get_project_for_viewer(project_id, viewer)
    return jsonify(project=project_detail_to_dict(
        project, show_status=show_status, show_rejection=show_rejection,
    )), 200