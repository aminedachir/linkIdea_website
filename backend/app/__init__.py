from flask import Flask

from .config import get_config
from .extensions import cors, db, jwt, migrate
from .utils.errors import register_error_handlers


def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(get_config(config_name))

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    from . import models  # noqa: F401  (registers models with SQLAlchemy metadata)
    from .api import register_blueprints
    from .cli import register_cli
    from .utils.jwt_callbacks import register_jwt_callbacks

    register_jwt_callbacks(jwt)

    register_blueprints(app)
    register_cli(app)
    register_error_handlers(app)
    return app
