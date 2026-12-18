from flask import Blueprint, jsonify


def create_api_blueprint() -> Blueprint:
    """Built per app so that create_app() can be called many times (tests)."""
    from .admin import admin_bp
    from .auth import auth_bp
    from .categories import categories_bp
    from .contacts import contacts_bp
    from .investors import investors_bp
    from .projects import projects_bp
    from .saved import saved_bp
    from .users import users_bp

    api_bp = Blueprint("api", __name__, url_prefix="/api/v1")

    @api_bp.get("/health")
    def health():
        return jsonify(status="ok")

    api_bp.register_blueprint(auth_bp)
    api_bp.register_blueprint(users_bp)
    api_bp.register_blueprint(categories_bp)
    api_bp.register_blueprint(investors_bp)
    api_bp.register_blueprint(projects_bp)
    api_bp.register_blueprint(saved_bp)
    api_bp.register_blueprint(contacts_bp)
    api_bp.register_blueprint(admin_bp)
    return api_bp


def register_blueprints(app):
    app.register_blueprint(create_api_blueprint())