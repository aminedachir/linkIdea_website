"""Contact requests: investor -> owner (optionally about a project)."""
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import ContactRequest, ContactRequestStatus, Project, ProjectStatus, Role, User
from ..utils.errors import ApiError

PG_MAX_INT = 2 ** 31 - 1


def _get_user_or_404(user_id: int) -> User:
    if not (1 <= user_id <= PG_MAX_INT):
        raise ApiError("Recipient not found.", 404, "not_found")
    user = db.session.get(User, user_id)
    if user is None or not user.is_active:
        raise ApiError("Recipient not found.", 404, "not_found")
    return user


def create_contact(sender: User, data: dict) -> ContactRequest:
    if sender.id == data["recipient_id"]:
        raise ApiError("You cannot contact yourself.", 422, "validation_error",
                       {"recipient_id": ["You cannot contact yourself."]})
    recipient = _get_user_or_404(data["recipient_id"])
    if recipient.role != Role.OWNER:
        raise ApiError("Recipient must be an owner.", 422, "validation_error",
                       {"recipient_id": ["Recipient must be an owner."]})

    project_id = data.get("project_id")
    if project_id is not None:
        if not (1 <= project_id <= PG_MAX_INT):
            raise ApiError("Project not found.", 404, "not_found")
        project = db.session.get(Project, project_id)
        if project is None or project.status != ProjectStatus.APPROVED:
            raise ApiError("Project not found.", 404, "not_found")
        if project.owner_id != recipient.id:
            raise ApiError("Validation failed.", 422, "validation_error",
                           {"project_id": ["Project does not belong to recipient."]})

    request_row = ContactRequest(
        sender_id=sender.id,
        recipient_id=recipient.id,
        project_id=project_id,
        message=data["message"],
        status=ContactRequestStatus.PENDING,
    )
    try:
        db.session.add(request_row)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return request_row


def list_inbox(user: User, *, page: int, per_page: int, status: str | None):
    stmt = select(ContactRequest).where(ContactRequest.recipient_id == user.id) \
        .options(selectinload(ContactRequest.sender), selectinload(ContactRequest.project))
    if status:
        stmt = stmt.where(ContactRequest.status == status)
    total = db.session.scalar(select(db.func.count()).select_from(stmt.subquery()))
    stmt = stmt.order_by(ContactRequest.created_at.desc(), ContactRequest.id.desc()) \
               .limit(per_page).offset((page - 1) * per_page)
    return list(db.session.scalars(stmt).unique()), total


def list_outbox(user: User, *, page: int, per_page: int, status: str | None):
    stmt = select(ContactRequest).where(ContactRequest.sender_id == user.id) \
        .options(selectinload(ContactRequest.recipient), selectinload(ContactRequest.project))
    if status:
        stmt = stmt.where(ContactRequest.status == status)
    total = db.session.scalar(select(db.func.count()).select_from(stmt.subquery()))
    stmt = stmt.order_by(ContactRequest.created_at.desc(), ContactRequest.id.desc()) \
               .limit(per_page).offset((page - 1) * per_page)
    return list(db.session.scalars(stmt).unique()), total


def _get_request_for_response(user: User, request_id: int) -> ContactRequest:
    if not (1 <= request_id <= PG_MAX_INT):
        raise ApiError("Request not found.", 404, "not_found")
    request_row = db.session.scalar(
        select(ContactRequest).where(ContactRequest.id == request_id).with_for_update()
    )
    if request_row is None or request_row.recipient_id != user.id:
        raise ApiError("Request not found.", 404, "not_found")
    return request_row


def accept_request(user: User, request_id: int) -> ContactRequest:
    row = _get_request_for_response(user, request_id)
    if row.status != ContactRequestStatus.PENDING:
        raise ApiError("Only pending requests can be accepted.", 409, "invalid_state")
    try:
        row.status = ContactRequestStatus.ACCEPTED
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return row


def decline_request(user: User, request_id: int) -> ContactRequest:
    row = _get_request_for_response(user, request_id)
    if row.status != ContactRequestStatus.PENDING:
        raise ApiError("Only pending requests can be declined.", 409, "invalid_state")
    try:
        row.status = ContactRequestStatus.DECLINED
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return row