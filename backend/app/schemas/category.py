"""Serialization of categories for API responses."""


def category_to_dict(category) -> dict:
    return {
        "id": category.id,
        "slug": category.slug,
        "name_ar": category.name_ar,
        "name_fr": category.name_fr,
        "name_en": category.name_en,
    }
