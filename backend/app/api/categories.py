from flask import Blueprint, jsonify

from ..models import Category
from ..schemas.category import category_to_dict

categories_bp = Blueprint("categories", __name__, url_prefix="/categories")


@categories_bp.get("")
def list_categories():
    """Public: no authentication. Stable order by id."""
    categories = Category.query.order_by(Category.id).all()
    return jsonify(categories=[category_to_dict(c) for c in categories]), 200
