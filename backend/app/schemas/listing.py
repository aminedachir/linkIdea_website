# app/schemas/listing.py
"""Serializers for public listing/detail responses.

These are intentionally separate from `user_to_dict` and `category_to_dict`'s broader
usages: public shapes must never leak email, phone, password hash, is_active, or
other account internals."""
from .category import category_to_dict


# ------------------------------------------------------------------ investors

def _money(value):
    return str(value) if value is not None else None


def investor_public_to_dict(user) -> dict:
    """Public investor card. Excludes email, phone, role, is_active, updated_at."""
    p = user.investor_profile
    return {
        "id": user.id,
        "full_name": user.full_name,
        "avatar_path": user.avatar_path,
        "title": p.title,
        "bio": p.bio,
        "location": p.location,
        "background": p.background,
        "budget_min": _money(p.budget_min),
        "budget_max": _money(p.budget_max),
        "sectors": [{"id": c.id, "slug": c.slug, "name_ar": c.name_ar,
                     "name_fr": c.name_fr, "name_en": c.name_en} for c in p.sectors],
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


# ------------------------------------------------------------------ projects

def _owner_public(user) -> dict:
    """Owner identity as visible to non-owners. Never email/phone/is_active."""
    return {"id": user.id, "full_name": user.full_name, "avatar_path": user.avatar_path}


def project_public_to_dict(project) -> dict:
    """Public project listing/detail shape (approved projects to everyone)."""
    return {
        "id": project.id,
        "title": project.title,
        "summary": project.summary,
        "description": project.description,
        "stage": project.stage,
        "amount_required": _money(project.amount_required),
        "expected_value": _money(project.expected_value),
        "location": project.location,
        "business_model": project.business_model,
        "category": category_to_dict(project.category),
        "owner": _owner_public(project.owner),
        "created_at": project.created_at.isoformat() if project.created_at else None,
    }


def project_detail_to_dict(project, *, show_status: bool, show_rejection: bool) -> dict:
    """Approved-shape plus status/rejection_reason when the viewer is the owner or an admin
    and the project is not approved."""
    data = project_public_to_dict(project)
    if show_status:
        data["status"] = project.status
    if show_rejection:
        data["rejection_reason"] = project.rejection_reason
    return data