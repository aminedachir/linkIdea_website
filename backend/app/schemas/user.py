"""Serialization of users for API responses. The password hash is never included."""


def user_to_dict(user) -> dict:
    data = {
        "id": user.id,
        "email": user.email,
        "phone": user.phone,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
        "avatar_path": user.avatar_path,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }
    if user.investor_profile:
        p = user.investor_profile
        data["profile"] = {
            "title": p.title, "location": p.location, "bio": p.bio, "background": p.background,
            "budget_min": str(p.budget_min) if p.budget_min is not None else None,
            "budget_max": str(p.budget_max) if p.budget_max is not None else None,
        }
    elif user.owner_profile:
        p = user.owner_profile
        data["profile"] = {"location": p.location, "bio": p.bio, "background": p.background}
    return data
