"""Project services.

Public reads (approved-only listing, role-aware detail) live alongside the new
owner CRUD and admin moderation. Every state change runs in one transaction and
rolls back on failure, matching services/users.py."""
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import Category, Project, ProjectStatus, Role, User
from ..schemas.public import PROJECT_SORTS
from ..utils.errors import ApiError

PG_MAX_INT = 2 ** 31 - 1


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# ------------------------------------------------------------------ public reads

def list_public_projects(*, page: int, per_page: int, q: str | None, category: str | None,
                         stage: str | None, location: str | None,
                         amount_min, amount_max, sort: str):
    stmt = (
        select(Project)
        .where(Project.status == ProjectStatus.APPROVED)
        .options(selectinload(Project.category), selectinload(Project.owner))
    )

    if q:
        like = f"%{_escape_like(q)}%"
        stmt = stmt.where(
            Project.title.ilike(like, escape="\\")
            | Project.summary.ilike(like, escape="\\")
            | Project.description.ilike(like, escape="\\")
        )
    if category:
        stmt = stmt.join(Category, Category.id == Project.category_id).where(Category.slug == category)
    if stage:
        stmt = stmt.where(Project.stage == stage)
    if location:
        stmt = stmt.where(Project.location.ilike(f"%{_escape_like(location)}%", escape="\\"))
    if amount_min is not None:
        stmt = stmt.where(Project.amount_required >= amount_min)
    if amount_max is not None:
        stmt = stmt.where(Project.amount_required <= amount_max)

    total = db.session.scalar(select(db.func.count()).select_from(stmt.subquery()))

    descending, column_name = PROJECT_SORTS[sort]
    column = Project.created_at if column_name is None else Project.amount_required
    primary = column.desc() if descending else column.asc()
    tiebreak = Project.id.desc() if descending else Project.id.asc()
    stmt = stmt.order_by(primary, tiebreak).limit(per_page).offset((page - 1) * per_page)
    return list(db.session.scalars(stmt).unique()), total


def get_project_for_viewer(project_id: int, viewer):
    """Return (project, show_status, show_rejection) or raise 404."""
    if not (1 <= project_id <= PG_MAX_INT):
        raise ApiError("Project not found.", 404, "not_found")

    project = db.session.scalar(
        select(Project)
        .where(Project.id == project_id)
        .options(selectinload(Project.category), selectinload(Project.owner))
    )
    if project is None:
        raise ApiError("Project not found.", 404, "not_found")

    viewer_id = getattr(viewer, "id", None)
    viewer_role = getattr(viewer, "role", None)
    is_admin = viewer_role == Role.ADMIN
    is_owner = viewer_id is not None and viewer_id == project.owner_id
    approved = project.status == ProjectStatus.APPROVED

    if not (approved or is_owner or is_admin):
        raise ApiError("Project not found.", 404, "not_found")

    privileged = (is_owner or is_admin) and not approved
    return project, privileged, privileged


# ------------------------------------------------------------------ owner CRUD

def _check_category(category_id: int) -> None:
    if db.session.scalar(select(Category.id).where(Category.id == category_id)) is None:
        raise ApiError("Validation failed.", 422, "validation_error",
                       {"category_id": ["Unknown category."]})


def create_project(owner: User, data: dict) -> Project:
    """Owner submits a new project. Always pending, never trusted from input."""
    _check_category(data["category_id"])
    project = Project(
        owner_id=owner.id,
        category_id=data["category_id"],
        title=data["title"],
        summary=data["summary"],
        description=data["description"],
        stage=data["stage"],
        amount_required=data["amount_required"],
        expected_value=data.get("expected_value"),
        location=data.get("location"),
        business_model=data.get("business_model"),
        status=ProjectStatus.PENDING,
    )
    try:
        db.session.add(project)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return project


def _get_own_project_for_write(owner: User, project_id: int) -> Project:
    if not (1 <= project_id <= PG_MAX_INT):
        raise ApiError("Project not found.", 404, "not_found")
    project = db.session.scalar(
        select(Project).where(Project.id == project_id).with_for_update()
    )
    if project is None or project.owner_id != owner.id:
        raise ApiError("Project not found.", 404, "not_found")
    return project


def update_own_project(owner: User, project_id: int, data: dict) -> Project:
    """Owner edits a pending or rejected project. Approved projects are read-only."""
    project = _get_own_project_for_write(owner, project_id)
    if project.status == ProjectStatus.APPROVED:
        raise ApiError("Approved projects cannot be edited.", 409, "invalid_state")
    if "category_id" in data:
        _check_category(data["category_id"])
    try:
        for key, value in data.items():
            setattr(project, key, value)
        # Any edit to a rejected project re-opens it for review.
        if project.status == ProjectStatus.REJECTED:
            project.status = ProjectStatus.PENDING
            project.rejection_reason = None
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return project


def delete_own_project(owner: User, project_id: int) -> None:
    project = _get_own_project_for_write(owner, project_id)
    if project.status not in (ProjectStatus.PENDING, ProjectStatus.REJECTED):
        raise ApiError("Only pending or rejected projects can be deleted.", 409, "invalid_state")
    try:
        db.session.delete(project)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


def list_own_projects(owner: User, *, page: int, per_page: int, status: str | None):
    stmt = (
        select(Project)
        .where(Project.owner_id == owner.id)
        .options(selectinload(Project.category))
    )
    if status:
        stmt = stmt.where(Project.status == status)

    total = db.session.scalar(select(db.func.count()).select_from(stmt.subquery()))
    stmt = stmt.order_by(Project.created_at.desc(), Project.id.desc()) \
               .limit(per_page).offset((page - 1) * per_page)
    return list(db.session.scalars(stmt).unique()), total


# ------------------------------------------------------------------ admin moderation

def admin_list_projects(*, page: int, per_page: int, status: str | None, category: str | None,
                        stage: str | None, q: str | None):
    stmt = select(Project).options(
        selectinload(Project.category),
        selectinload(Project.owner),
    )
    if status:
        stmt = stmt.where(Project.status == status)
    if category:
        stmt = stmt.join(Category, Category.id == Project.category_id).where(Category.slug == category)
    if stage:
        stmt = stmt.where(Project.stage == stage)
    if q:
        like = f"%{_escape_like(q)}%"
        stmt = stmt.where(
            Project.title.ilike(like, escape="\\") | Project.summary.ilike(like, escape="\\")
        )

    total = db.session.scalar(select(db.func.count()).select_from(stmt.subquery()))
    stmt = stmt.order_by(Project.created_at.desc(), Project.id.desc()) \
               .limit(per_page).offset((page - 1) * per_page)
    return list(db.session.scalars(stmt).unique()), total


def _get_project_for_moderation(project_id: int) -> Project:
    if not (1 <= project_id <= PG_MAX_INT):
        raise ApiError("Project not found.", 404, "not_found")
    project = db.session.scalar(
        select(Project).where(Project.id == project_id).with_for_update()
    )
    if project is None:
        raise ApiError("Project not found.", 404, "not_found")
    return project


def approve_project(_admin: User, project_id: int) -> Project:
    project = _get_project_for_moderation(project_id)
    if project.status != ProjectStatus.PENDING:
        raise ApiError("Only pending projects can be approved.", 409, "invalid_state")
    try:
        project.status = ProjectStatus.APPROVED
        project.rejection_reason = None
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return project


def reject_project(_admin: User, project_id: int, reason: str) -> Project:
    project = _get_project_for_moderation(project_id)
    if project.status != ProjectStatus.PENDING:
        raise ApiError("Only pending projects can be rejected.", 409, "invalid_state")
    reason = (reason or "").strip()
    if not reason:
        raise ApiError("Validation failed.", 422, "validation_error",
                       {"rejection_reason": ["A reason is required."]})
    try:
        project.status = ProjectStatus.REJECTED
        project.rejection_reason = reason
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return project