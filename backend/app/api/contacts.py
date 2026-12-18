from flask import Blueprint, jsonify, request
from flask_jwt_extended import current_user
from marshmallow import ValidationError

from ..models import ContactRequestStatus
from ..schemas.contact import ContactCreateSchema
from ..services.contacts import (
    accept_request, create_contact, decline_request, list_inbox, list_outbox,
)
from ..utils.auth import role_required
from ..utils.errors import ApiError
from ..utils.pagination import DEFAULT_PER_PAGE, MAX_PER_PAGE, pagination_meta

contacts_bp = Blueprint("contacts", __name__, url_prefix="/contacts")


def _contact_to_dict(row) -> dict:
    return {
        "id": row.id,
        "sender_id": row.sender_id,
        "sender_name": row.sender.full_name if row.sender else None,
        "recipient_id": row.recipient_id,
        "recipient_name": row.recipient.full_name if getattr(row, "recipient", None) else None,
        "project_id": row.project_id,
        "project_title": row.project.title if row.project else None,
        "message": row.message,
        "status": row.status,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def _parse_paging():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", DEFAULT_PER_PAGE, type=int)
    if page < 1 or not (1 <= per_page <= MAX_PER_PAGE):
        raise ApiError("Validation failed.", 422, "validation_error",
                       {"page": ["page must be >= 1 and per_page between 1 and 100."]})
    status = request.args.get("status") or None
    if status and status not in ContactRequestStatus.ALL:
        raise ApiError("Validation failed.", 422, "validation_error",
                       {"status": ["Unknown status."]})
    return page, per_page, status


@contacts_bp.post("")
@role_required("investor")
def create_contact_endpoint():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be a JSON object.", 400, "invalid_json")
    try:
        data = ContactCreateSchema().load(payload)
    except ValidationError as err:
        raise ApiError("Validation failed.", 422, "validation_error", err.messages)
    row = create_contact(current_user, data)
    return jsonify(contact=_contact_to_dict(row)), 201


@contacts_bp.get("/inbox")
@role_required("owner")
def inbox_endpoint():
    page, per_page, status = _parse_paging()
    rows, total = list_inbox(current_user, page=page, per_page=per_page, status=status)
    return jsonify(
        contacts=[_contact_to_dict(r) for r in rows],
        pagination=pagination_meta(page, per_page, total),
    ), 200


@contacts_bp.get("/outbox")
@role_required("investor")
def outbox_endpoint():
    page, per_page, status = _parse_paging()
    rows, total = list_outbox(current_user, page=page, per_page=per_page, status=status)
    return jsonify(
        contacts=[_contact_to_dict(r) for r in rows],
        pagination=pagination_meta(page, per_page, total),
    ), 200


@contacts_bp.post("/<int:request_id>/accept")
@role_required("owner")
def accept_endpoint(request_id):
    row = accept_request(current_user, request_id)
    return jsonify(contact=_contact_to_dict(row)), 200


@contacts_bp.post("/<int:request_id>/decline")
@role_required("owner")
def decline_endpoint(request_id):
    row = decline_request(current_user, request_id)
    return jsonify(contact=_contact_to_dict(row)), 200