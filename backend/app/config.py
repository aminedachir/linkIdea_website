"""Environment-based configuration. All secrets come from environment variables."""
import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


class BaseConfig:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB request cap
    CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", "")
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.environ.get("JWT_ACCESS_MINUTES", "15")))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=int(os.environ.get("JWT_REFRESH_DAYS", "30")))


class DevelopmentConfig(BaseConfig):
    DEBUG = True

    def __init__(self):
        self.SECRET_KEY = _require("SECRET_KEY")
        self.JWT_SECRET_KEY = _require("JWT_SECRET_KEY")
        self.SQLALCHEMY_DATABASE_URI = _require("DATABASE_URL")


class ProductionConfig(BaseConfig):
    DEBUG = False

    def __init__(self):
        self.SECRET_KEY = _require("SECRET_KEY")
        self.JWT_SECRET_KEY = _require("JWT_SECRET_KEY")
        self.SQLALCHEMY_DATABASE_URI = _require("DATABASE_URL")
        if len(self.JWT_SECRET_KEY) < 32 or len(self.SECRET_KEY) < 32:
            raise RuntimeError("SECRET_KEY and JWT_SECRET_KEY must be at least 32 characters in production")


class TestingConfig(BaseConfig):
    """Fixed throwaway values are fine here: used only by the test suite, never deployed."""
    TESTING = True
    SECRET_KEY = "test-secret-key-not-for-production-0000"
    JWT_SECRET_KEY = "test-jwt-secret-key-not-for-production-00"
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")


CONFIGS = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config(name: str | None = None):
    name = name or os.environ.get("FLASK_ENV", "development")
    try:
        cls = CONFIGS[name]
    except KeyError:
        raise RuntimeError(f"Unknown config '{name}'. Use one of: {', '.join(CONFIGS)}")
    return cls() if name != "testing" else cls
