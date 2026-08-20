"""Optional standalone HTTP adapter for integrating the AI engine with FastAPI."""

from dataclasses import asdict
from functools import lru_cache
import logging
import time

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile

from config.settings import get_settings
from core.errors import AIEngineError, ModelLoadError
from services.engine import FaceLinkEngine

app = FastAPI(title="FaceLink AI Engine", version="1.0.0", description="Independent face detection, embedding, and recognition service.")
logger = logging.getLogger("facelink.ai")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@app.middleware("http")
async def request_logging(request, call_next):
    """Log endpoint latency and status without logging uploaded media."""

    started = time.perf_counter()
    response = await call_next(request)
    logger.info("%s %s -> %s in %.1fms", request.method, request.url.path, response.status_code, (time.perf_counter() - started) * 1000)
    return response


def validate_upload(file: UploadFile, content_length: int | None = None) -> None:
    """Reject unsupported direct AI-service uploads before reading the body."""

    if file.content_type not in {"image/jpeg", "image/png", "image/webp", "video/mp4", "video/quicktime", "video/webm"}:
        raise HTTPException(status_code=415, detail="Unsupported media type")
    if content_length and content_length > get_settings().max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Media exceeds configured size limit")


def require_service_key(x_ai_engine_key: str | None = Header(default=None)) -> None:
    """Require the shared backend-to-engine key when one is configured."""

    expected = get_settings().service_api_key
    if expected and x_ai_engine_key != expected:
        raise HTTPException(status_code=401, detail="Invalid AI Engine service key")


@lru_cache
def get_engine() -> FaceLinkEngine:
    """Create the process-wide engine and load models only once."""

    return FaceLinkEngine(get_settings())


@app.get("/health")
def health() -> dict[str, object]:
    """Report whether the engine has loaded and how many vectors are indexed."""

    try:
        engine = get_engine()
        return {"status": "ok", **engine.health()}
    except ModelLoadError as exc:
        return {"status": "degraded", "detail": str(exc)}


@app.get("/metrics")
def metrics() -> dict[str, object]:
    """Expose runtime metrics for dashboard and operational monitoring."""

    return get_engine().health()["metrics"]


@app.post("/v1/persons/{person_id}/references")
async def register_person(person_id: str, images: list[UploadFile] = File(...), _: None = Depends(require_service_key)) -> dict[str, object]:
    """Register reference photographs for a missing person."""

    try:
        for image in images:
            validate_upload(image)
        ids = get_engine().register_missing_person(person_id, [await image.read() for image in images])
        return {"person_id": person_id, "embedding_ids": ids}
    except AIEngineError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/v1/recognize/image")
async def recognize_image(file: UploadFile = File(...), _: None = Depends(require_service_key)) -> dict[str, object]:
    """Recognize every usable face in an uploaded image."""

    try:
        validate_upload(file)
        observations = get_engine().recognize_image(await file.read())
        return {"faces": [{"bbox": item.bbox, "matches": [asdict(match) for match in item.matches]} for item in observations]}
    except AIEngineError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/v1/recognize/tracked/{camera_id}")
async def recognize_tracked(camera_id: str, file: UploadFile = File(...), _: None = Depends(require_service_key)) -> dict[str, object]:
    """Detect all faces while re-identifying only new or degraded tracks."""

    try:
        validate_upload(file)
        return get_engine().recognize_tracked(camera_id, await file.read())
    except AIEngineError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/v1/tracking/{camera_id}/reset")
async def reset_tracking(camera_id: str, _: None = Depends(require_service_key)) -> dict[str, str]:
    """Reset the independent tracker session for one camera."""

    get_engine().reset_tracking(camera_id)
    return {"camera_id": camera_id, "status": "reset"}


@app.post("/v1/recognize/video")
async def recognize_video(file: UploadFile = File(...), _: None = Depends(require_service_key)) -> dict[str, object]:
    """Process an uploaded video using configured frame sampling."""

    import tempfile
    from pathlib import Path

    suffix = Path(file.filename or "video.mp4").suffix or ".mp4"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temporary:
        temporary.write(await file.read())
        path = temporary.name
    try:
        validate_upload(file)
        return {"matches": get_engine().recognize_video(path)}
    except AIEngineError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        Path(path).unlink(missing_ok=True)
