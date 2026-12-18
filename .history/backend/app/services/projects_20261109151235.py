# app/services/projects.py
"""Public project listing and role-aware detail.

Listing is approved-only for everyone. Detail applies the access matrix:
guest/investor -> approved only; owner -> approved or own; admin -> any.
Inaccessible or missing -> 404 (no existence oracle)."""
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import Category, Project, ProjectStatus, Role, User
from ..schemas.public import PROJECT_SORTS
from ..utils.errors import ApiError

PG_MAX_INT = 2 ** 31 - 1


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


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


def get_project_for_viewer(project_id: int, viewer: User | None) -> tuple[Project, bool, bool]:
    """Return (project, show_status, show_rejection) or raise 404.

    show_status / show_rejection are only True for the owner or an admin viewing a
    non-approved project; approved projects never expose either field."""
    if not (1 <= project_id <= PG_MAX_INT):
        raise ApiError("Project not found.", 404, "not_found")

    project = db.session.scalar(
        select(Project)
        .where(Project.id == project_id)
        .options(selectinload(Project.category), selectinload(Project.owner))
    )
    if project is None:
        raise ApiError("Project not found.", 404, "not_found")

    is_admin = viewer is not None and viewer.role == Role.ADMIN
    is_owner = viewer is not None and viewer.id == project.owner_id
    approved = project.status == ProjectStatus.APPROVED

    if not (approved or is_owner or is_admin):
        raise ApiError("Project not found.", 404, "not_found")

    privileged = (is_owner or is_admin) and not approved
    return project, privileged, privileged