"""Environment-backed settings for the independent AI engine."""

from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AI_ENGINE_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Runtime configuration and safety thresholds."""

    environment: str = "development"
    model_name: str = "buffalo_l"
    model_root: Path = AI_ENGINE_ROOT / "models"
    index_path: Path = AI_ENGINE_ROOT / "storage/facelink.index"
    metadata_path: Path = AI_ENGINE_ROOT / "storage/facelink.metadata.json"
    detector_min_confidence: float = 0.65
    # Candidate retrieval is intentionally lower than the backend alert policy.
    # This lets the tracker retain plausible identities from compressed reference
    # images without creating a notification until the higher officer-review
    # threshold is met.
    recognition_threshold: float = 0.45
    top_k: int = 5
    video_frame_stride: int = 15
    max_image_dimension: int = 1600
    max_upload_size_mb: int = 500
    stream_frame_interval: float = 0.25
    quality_min_blur_score: float = 35.0
    quality_min_brightness: float = 25.0
    quality_max_brightness: float = 235.0
    quality_min_contrast: float = 12.0
    # Reference photographs are often compressed family/ID images. Enrollment may
    # use a more tolerant quality gate, while live recognition remains strict.
    reference_min_blur_score: float = 6.0
    reference_min_face_size: int = 80
    max_faces_per_frame: int = 5
    tracking_iou_threshold: float = 0.35
    tracking_max_age_frames: int = 15
    tracking_reidentification_interval_frames: int = 10
    metrics_enabled: bool = True
    detection_retention_days: int = 30
    backend_callback_url: str | None = None
    service_api_key: str = ""
    model_config = SettingsConfigDict(
        env_file=AI_ENGINE_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        """Require service authentication in production."""

        if self.environment.lower() in {"production", "prod"} and len(self.service_api_key) < 16:
            raise ValueError("SERVICE_API_KEY must be configured in production")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide immutable settings instance."""

    return Settings()
