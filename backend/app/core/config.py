from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    APP_NAME: str = "AI Lost Item Finder"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    # Database (SQLite locally or PostgreSQL in production)
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'lost_and_found.db').as_posix()}"

    # Security & JWT
    SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    RATE_LIMIT_ENABLED: bool = True

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # File Uploads (uses Cloudinary in production when all 3 keys are set; local disk fallback otherwise)
    UPLOAD_DIR: str = str(BASE_DIR / "app" / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 5
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    CLOUDINARY_FOLDER: str = "lost-and-found"

    # Designated Initial Administrator Configuration (must come from env)
    ADMIN_USERNAME: str = "DavidSamson"
    ADMIN_EMAIL: str = ""
    ADMIN_SETUP_KEY: str = ""

    # AI Matching Configuration
    AI_MODEL_NAME: str = "all-MiniLM-L6-v2"
    AI_ENABLE_MODEL: bool = True
    MATCH_WEIGHT_DESCRIPTION: float = 0.40
    MATCH_WEIGHT_CATEGORY: float = 0.20
    MATCH_WEIGHT_COLOUR: float = 0.15
    MATCH_WEIGHT_LOCATION: float = 0.15
    MATCH_WEIGHT_DATE: float = 0.10
    MATCH_MIN_THRESHOLD: float = 40.0

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    @field_validator("DATABASE_URL")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        url = (v or "").strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str, info) -> str:
        if v and len(v) >= 16:
            return v
        # Allow an ephemeral dev key only in local development; never hardcode a production secret.
        env = info.data.get("ENVIRONMENT", "development")
        if env.lower() == "production":
            raise ValueError("SECRET_KEY must be set to a strong secret in production.")
        return v or "dev-only-insecure-ephemeral-key-change-me"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def cloudinary_enabled(self) -> bool:
        return bool(
            self.CLOUDINARY_CLOUD_NAME.strip()
            and self.CLOUDINARY_API_KEY.strip()
            and self.CLOUDINARY_API_SECRET.strip()
        )


_env_path = BASE_DIR / ".env"


def _env_mtime() -> float:
    try:
        return _env_path.stat().st_mtime
    except OSError:
        return 0.0


@lru_cache
def _cached_settings(_mtime: float) -> Settings:
    return Settings()


def get_settings() -> Settings:
    return _cached_settings(_env_mtime())


get_settings.cache_clear = _cached_settings.cache_clear
