"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    app_name: str = "FaceLink API"
    environment: str = "development"
    debug: bool = False
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_database: str = "facelink"
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    storage_root: Path = Path("storage")
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""
    cloudinary_folder: str = "facelink"
    max_upload_size_mb: int = 500
    allowed_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    log_level: str = "INFO"
    ai_engine_url: str = "http://127.0.0.1:8010"
    ai_engine_timeout_seconds: float = 60.0
    ai_engine_api_key: str = ""
    # Alerts remain more conservative than AI candidate retrieval. Officers
    # still review every surfaced surveillance match before a case decision.
    surveillance_recognition_threshold: float = 0.48
    surveillance_frame_skip: int = 5
    surveillance_alert_cooldown_seconds: int = 60
    surveillance_max_faces_per_frame: int = 5
    surveillance_max_concurrent_cameras: int = 4
    surveillance_detection_retention_days: int = 30
    surveillance_worker_max_restarts: int = 3
    surveillance_worker_restart_delay_seconds: float = 2.0
    surveillance_processing_timeout_seconds: float = 15.0

    # Keep one active local configuration file; never commit its secrets.
    model_config = SettingsConfigDict(env_file=BACKEND_ENV_FILE, env_file_encoding="utf-8", extra="ignore", case_sensitive=False, enable_decoding=False)

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: str | list[str]) -> list[str]:
        return [origin.strip() for origin in value.split(",")] if isinstance(value, str) else value

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value: bool | str) -> bool:
        if isinstance(value, str) and value.lower() in {"release", "production", "prod", "false", "0", "no"}:
            return False
        if isinstance(value, str) and value.lower() in {"development", "dev", "true", "1", "yes"}:
            return True
        return value

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def cloudinary_configured(self) -> bool:
        return all((self.cloudinary_cloud_name, self.cloudinary_api_key, self.cloudinary_api_secret))

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        """Prevent accidental production startup with demo credentials."""

        if self.environment.lower() in {"production", "prod"} and (self.jwt_secret_key == "change-me-in-production" or len(self.jwt_secret_key) < 32):
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters in production")
        if self.environment.lower() in {"production", "prod"} and len(self.ai_engine_api_key) < 16:
            raise ValueError("AI_ENGINE_API_KEY must be configured in production")
        if self.max_upload_size_mb <= 0:
            raise ValueError("MAX_UPLOAD_SIZE_MB must be positive")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
