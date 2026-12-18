"""Investor save/unsave. Idempotent POST (already saved -> no-op, 200)."""
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import Project, ProjectStatus, SavedProject, User
from ..utils.errors import ApiError

PG_MAX_INT = 2 ** 31 - 1


def _get_project_or_404(project_id: int) -> Project:
    if not (1 <= project_id <= PG_MAX_INT):
        raise ApiError("Project not found.", 404, "not_found")
    project = db.session.scalar(
        select(Project).where(Project.id == project_id)
        .options(selectinload(Project.category), selectinload(Project.owner))
    )
    if project is None:
        raise ApiError("Project not found.", 404, "not_found")
    return project


def save_project(investor: User, project_id: int) -> Project:
    project = _get_project_or_404(project_id)
    if project.status != ProjectStatus.APPROVED:
        # Do not reveal the existence of non-approved projects.
        raise ApiError("Project not found.", 404, "not_found")
    try:
        existing = db.session.get(SavedProject, (investor.id, project_id))
        if existing is not None:
            return project  # idempotent
        db.session.add(SavedProject(user_id=investor.id, project_id=project_id))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return project


def unsave_project(investor: User, project_id: int) -> None:
    if not (1 <= project_id <= PG_MAX_INT):
        raise ApiError("Project not found.", 404, "not_found")
    try:
        existing = db.session.get(SavedProject, (investor.id, project_id))
        if existing is None:
            raise ApiError("Project not found.", 404, "not_found")
        db.session.delete(existing)
        db.session.commit()
    except ApiError:
        raise
    except Exception:
        db.session.rollback()
        raise


def list_saved(investor: User, *, page: int, per_page: int):
    base = (
        select(SavedProject)
        .where(SavedProject.user_id == investor.id)
        .options(
            selectinload(SavedProject.project).selectinload(Project.category),
            selectinload(SavedProject.project).selectinload(Project.owner),
        )
    )
    total = db.session.scalar(select(db.func.count()).select_from(base.subquery()))
    rows = db.session.scalars(
        base.order_by(SavedProject.created_at.desc(), SavedProject.project_id.desc())
            .limit(per_page).offset((page - 1) * per_page)
    ).unique().all()
    return [r.project for r in rows], total