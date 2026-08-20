"""FaceLink REST API routers."""

import json
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response

from app.api.dependencies import get_analytics_service, get_auth_service, get_case_service, get_current_officer, get_map_service, get_match_service, get_notification_service, get_optional_officer, get_sighting_service, get_surveillance_service, require_roles
from app.core.database import database_health
from app.schemas.auth import LoginRequest, OfficerResponse, RefreshRequest, TokenResponse
from app.schemas.cases import MissingPersonCreate, MissingPersonUpdate, StatusUpdate
from app.schemas.common import HealthResponse, Message, Page
from app.schemas.matches import MatchDecision
from app.schemas.notifications import NotificationRead
from app.schemas.sightings import SightingCreate, SightingUpdate
from app.schemas.surveillance import CameraCreate, CameraUpdate, SurveillanceSettings
from app.services.services import AuthService, CaseService, MapService, MatchService, NotificationService, SightingService
from app.utils.storage import ALLOWED_IMAGE_TYPES, ALLOWED_VIDEO_TYPES, save_upload


system_router = APIRouter(prefix="/api/v1", tags=["System"])
auth_router = APIRouter(prefix="/auth", tags=["Authentication"])
officer_router = APIRouter(prefix="/officers", tags=["Officers"])
case_router = APIRouter(prefix="/cases", tags=["Missing Persons"])
sighting_router = APIRouter(prefix="/sightings", tags=["Sightings"])
match_router = APIRouter(prefix="/matches", tags=["Matches"])
notification_router = APIRouter(prefix="/notifications", tags=["Notifications"])
analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])
map_router = APIRouter(prefix="/maps", tags=["Maps"])
cctv_router = APIRouter(prefix="/cctv", tags=["CCTV"])
surveillance_router = APIRouter(prefix="/surveillance", tags=["Surveillance"])


@system_router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    is_healthy = await database_health()
    return HealthResponse(status="ok" if is_healthy else "degraded", database="connected" if is_healthy else "unavailable", timestamp=datetime.now(timezone.utc))


@auth_router.post("/login", response_model=TokenResponse, summary="Authenticate an officer")
async def login(payload: LoginRequest, service: AuthService = Depends(get_auth_service)) -> TokenResponse:
    return TokenResponse(**await service.login(str(payload.email), payload.password))


@auth_router.post("/refresh", response_model=TokenResponse, summary="Refresh an access token")
async def refresh(payload: RefreshRequest, service: AuthService = Depends(get_auth_service)) -> TokenResponse:
    return TokenResponse(**await service.refresh(payload.refresh_token))


@auth_router.get("/me", response_model=OfficerResponse, summary="Get the current officer")
async def me(current: dict = Depends(get_current_officer)) -> OfficerResponse:
    return OfficerResponse(**current)


@officer_router.get("/me", response_model=OfficerResponse, summary="Get the current officer profile")
async def officer_me(current: dict = Depends(get_current_officer)) -> OfficerResponse:
    return OfficerResponse(**current)


@officer_router.get("/", response_model=Page, summary="List officers")
async def list_officers(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), current: dict = Depends(require_roles("supervisor"))) -> Page:
    from app.repositories.mongo import MongoRepository
    from app.core.database import get_database
    items, total = await MongoRepository(get_database(), "officers").list({}, page=page, page_size=page_size, sort=[("last_name", 1)])
    return Page(items=[{key: value for key, value in item.items() if key != "password_hash"} for item in items], page=page, page_size=page_size, total=total)


@case_router.post("/", status_code=status.HTTP_201_CREATED, summary="Create a missing-person case")
async def create_case(payload: MissingPersonCreate, service: CaseService = Depends(get_case_service), current: dict = Depends(get_current_officer)) -> dict:
    return await service.create(payload.model_dump(mode="python"), current["officer_id"])


@case_router.post("/with-images", status_code=status.HTTP_201_CREATED, summary="Create a missing-person case with reference photographs")
async def create_case_with_images(
    background_tasks: BackgroundTasks,
    payload: str = Form(..., description="JSON encoded missing-person registration data"),
    images: list[UploadFile] = File(..., description="One or more reference photographs"),
    service: CaseService = Depends(get_case_service),
    current: dict = Depends(get_current_officer),
) -> dict:
    """Validate and store a registration, then index references in the background."""
    if not images:
        raise HTTPException(status_code=422, detail="At least one reference image is required")
    try:
        raw_payload = json.loads(payload)
        if not isinstance(raw_payload, dict):
            raise TypeError("registration payload must be an object")
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="payload must be valid registration JSON") from exc

    media = []
    for image in images:
        try:
            media.append(await save_upload(image, "references", ALLOWED_IMAGE_TYPES))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    raw_payload["reference_images"] = media
    try:
        document = MissingPersonCreate.model_validate(raw_payload).model_dump(mode="python")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="registration data is invalid") from exc
    created = await service.create(document, current["officer_id"])
    background_tasks.add_task(service.index_references, created["case_id"])
    return created


@case_router.get("/", response_model=Page, summary="List missing-person cases")
async def list_cases(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), status_filter: str | None = Query(default=None, alias="status"), assigned_to_me: bool = False, service: CaseService = Depends(get_case_service), current: dict = Depends(get_current_officer)) -> Page:
    items, total = await service.list(page, page_size, status_filter, current["officer_id"] if assigned_to_me else None)
    return Page(items=items, page=page, page_size=page_size, total=total)


@case_router.get("/{case_id}", summary="Get a missing-person case")
async def get_case(case_id: str, service: CaseService = Depends(get_case_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.get(case_id)


@case_router.post("/{case_id}/reindex", summary="Retry AI indexing for a case")
async def reindex_case(case_id: str, service: CaseService = Depends(get_case_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.reindex(case_id)


@case_router.patch("/{case_id}", summary="Update a missing-person case")
async def update_case(case_id: str, payload: MissingPersonUpdate, service: CaseService = Depends(get_case_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.update(case_id, payload.model_dump(mode="python", exclude_unset=True))


@case_router.patch("/{case_id}/status", summary="Update case status")
async def update_case_status(case_id: str, payload: StatusUpdate, service: CaseService = Depends(get_case_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.update(case_id, payload.model_dump())


@case_router.delete("/{case_id}", response_model=Message, summary="Delete a case")
async def delete_case(case_id: str, service: CaseService = Depends(get_case_service), _: dict = Depends(require_roles("supervisor"))) -> Message:
    await service.delete(case_id)
    return Message(message="Case deleted")


@sighting_router.post("/", status_code=status.HTTP_201_CREATED, summary="Submit an anonymous or officer sighting")
async def create_sighting(background_tasks: BackgroundTasks, location: str = Form(...), description: str | None = Form(default=None), is_anonymous: bool = Form(default=True), source: str = Form(default="public"), files: list[UploadFile] = File(...), service: SightingService = Depends(get_sighting_service), current: dict | None = Depends(get_optional_officer)) -> dict:
    if not files:
        raise HTTPException(status_code=400, detail="At least one image or video is required")
    try:
        payload = SightingCreate(location=json.loads(location), description=description, is_anonymous=is_anonymous, source=source)
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=422, detail="location must be valid GeoJSON JSON") from exc
    media = []
    for upload in files:
        allowed = ALLOWED_VIDEO_TYPES if upload.content_type in ALLOWED_VIDEO_TYPES else ALLOWED_IMAGE_TYPES
        try:
            media.append(await save_upload(upload, "sightings", allowed))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    result = await service.create(payload.model_dump(mode="python"), media, current.get("officer_id") if current else None, process_ai=False)
    background_tasks.add_task(service.process_ai, result["sighting_id"], media)
    return result


@sighting_router.get("/", response_model=Page, summary="List sightings")
async def list_sightings(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), status_filter: str | None = Query(default=None, alias="status"), service: SightingService = Depends(get_sighting_service), _: dict = Depends(get_current_officer)) -> Page:
    items, total = await service.list(page, page_size, status_filter)
    return Page(items=items, page=page, page_size=page_size, total=total)


@sighting_router.get("/{sighting_id}", summary="Get a sighting")
async def get_sighting(sighting_id: str, service: SightingService = Depends(get_sighting_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.get(sighting_id)


@sighting_router.patch("/{sighting_id}/status", summary="Update sighting processing status")
async def update_sighting(sighting_id: str, payload: SightingUpdate, service: SightingService = Depends(get_sighting_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.update_status(sighting_id, payload.status)


@match_router.get("/", response_model=Page, summary="List AI matches")
async def list_matches(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), status_filter: str | None = Query(default=None, alias="status"), case_id: str | None = None, service: MatchService = Depends(get_match_service), _: dict = Depends(get_current_officer)) -> Page:
    items, total = await service.list(page, page_size, status_filter, case_id)
    return Page(items=items, page=page, page_size=page_size, total=total)


@match_router.get("/{match_id}", summary="Get an AI match")
async def get_match(match_id: str, service: MatchService = Depends(get_match_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.get(match_id)


@match_router.post("/{match_id}/decision", summary="Accept, reject, or escalate an AI match")
async def decide_match(match_id: str, payload: MatchDecision, service: MatchService = Depends(get_match_service), current: dict = Depends(get_current_officer)) -> dict:
    return await service.decide(match_id, payload.decision, payload.notes, current["officer_id"])


@notification_router.get("/", response_model=Page, summary="List officer notifications")
async def list_notifications(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), unread_only: bool = False, service: NotificationService = Depends(get_notification_service), current: dict = Depends(get_current_officer)) -> Page:
    items, total = await service.list(current["officer_id"], page, page_size, unread_only)
    return Page(items=items, page=page, page_size=page_size, total=total)


@notification_router.get("/unread-count", summary="Get unread notification count")
async def unread_count(service: NotificationService = Depends(get_notification_service), current: dict = Depends(get_current_officer)) -> dict[str, int]:
    return {"count": await service.unread_count(current["officer_id"])}


@notification_router.patch("/{notification_id}/read", summary="Mark a notification as read")
async def mark_notification_read(notification_id: str, _: NotificationRead, service: NotificationService = Depends(get_notification_service), current: dict = Depends(get_current_officer)) -> dict:
    return await service.mark_read(notification_id, current["officer_id"])


@analytics_router.get("/dashboard", summary="Get dashboard analytics")
async def dashboard_analytics(service=Depends(get_analytics_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.dashboard()


@map_router.get("/markers", summary="Get case and sighting map markers")
async def map_markers(service: MapService = Depends(get_map_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.markers()


@map_router.get("/missing-persons", summary="Get missing-person map features")
async def map_missing_persons(service: MapService = Depends(get_map_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.missing_persons()


@map_router.get("/sightings", summary="Get sighting map features")
async def map_sightings(service: MapService = Depends(get_map_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.sightings()


@map_router.get("/matches", summary="Get verified-match map features")
async def map_matches(service: MapService = Depends(get_map_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.matches()


@map_router.get("/cameras", summary="Get camera map features")
async def map_cameras(service: MapService = Depends(get_map_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.cameras()


@cctv_router.post("/upload", status_code=status.HTTP_201_CREATED, summary="Upload CCTV video")
async def upload_cctv(background_tasks: BackgroundTasks, camera_name: str = Form(...), location: str = Form(...), captured_at: str | None = Form(default=None), file: UploadFile = File(...), service: SightingService = Depends(get_sighting_service), current: dict = Depends(get_current_officer)) -> dict:
    try:
        media = [await save_upload(file, "cctv", ALLOWED_VIDEO_TYPES)]
        payload = SightingCreate(location=json.loads(location), description=f"CCTV upload from {camera_name}", source="cctv", is_anonymous=False, captured_at=datetime.fromisoformat(captured_at) if captured_at else None)
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    result = await service.create(payload.model_dump(mode="python"), media, current["officer_id"], process_ai=False)
    background_tasks.add_task(service.process_ai, result["sighting_id"], media)
    return result


@surveillance_router.get("/cameras", summary="List managed surveillance cameras")
async def surveillance_cameras(service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> dict:
    cameras = await service.list_cameras()
    return {"cameras": cameras, "online": sum(item.get("status") == "online" for item in cameras), "total": len(cameras)}


@surveillance_router.post("/cameras", status_code=status.HTTP_201_CREATED, summary="Register a surveillance camera")
async def create_surveillance_camera(payload: CameraCreate, service=Depends(get_surveillance_service), current: dict = Depends(get_current_officer)) -> dict:
    return await service.create_camera(payload.model_dump(), current["officer_id"])


@surveillance_router.patch("/cameras/{camera_id}", summary="Update a surveillance camera")
async def update_surveillance_camera(camera_id: str, payload: CameraUpdate, service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.update_camera(camera_id, payload.model_dump(exclude_none=True))


@surveillance_router.delete("/cameras/{camera_id}", response_model=Message, summary="Delete a surveillance camera")
async def delete_surveillance_camera(camera_id: str, service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> Message:
    await service.delete_camera(camera_id)
    return Message(message="Camera deleted")


@surveillance_router.post("/cameras/{camera_id}/start", summary="Start a surveillance camera")
async def start_surveillance_camera(camera_id: str, service=Depends(get_surveillance_service), current: dict = Depends(get_current_officer)) -> dict:
    return await service.start_camera(camera_id, current["officer_id"])


@surveillance_router.post("/cameras/{camera_id}/stop", summary="Stop a surveillance camera")
async def stop_surveillance_camera(camera_id: str, service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.stop_camera(camera_id)


@surveillance_router.post("/cameras/{camera_id}/reconnect", summary="Reconnect a surveillance camera")
async def reconnect_surveillance_camera(camera_id: str, service=Depends(get_surveillance_service), current: dict = Depends(get_current_officer)) -> dict:
    return await service.reconnect_camera(camera_id, current["officer_id"])


@surveillance_router.get("/cameras/{camera_id}/snapshot", summary="Get the latest managed camera frame")
async def surveillance_camera_snapshot(camera_id: str, service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> Response:
    """Serve the newest camera frame to an authorized officer preview."""

    frame = await service.latest_frame(camera_id)
    if frame is None:
        raise HTTPException(status_code=409, detail="Camera has not produced a frame yet")
    return Response(content=frame, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@surveillance_router.get("/detections", summary="List surveillance detection history")
async def surveillance_detections(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), status_filter: str | None = Query(default=None, alias="status"), service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> Page:
    items, total = await service.detections(page, page_size, status_filter)
    return Page(items=items, page=page, page_size=page_size, total=total)


@surveillance_router.patch("/detections/{detection_id}", summary="Review a surveillance detection")
async def review_surveillance_detection(detection_id: str, decision: str = Query(..., pattern="^(reviewed|dismissed)$"), service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.mark_detection(detection_id, decision)


@surveillance_router.get("/tracks", summary="List tracked-person history")
async def surveillance_tracks(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), camera_id: str | None = None, service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> Page:
    items, total = await service.tracks(page, page_size, camera_id)
    return Page(items=items, page=page, page_size=page_size, total=total)


@surveillance_router.get("/settings", summary="Get live surveillance settings")
async def surveillance_settings(service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.settings_payload()


@surveillance_router.patch("/settings", summary="Update live surveillance settings")
async def update_surveillance_settings(payload: SurveillanceSettings, service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> dict:
    return await service.update_settings(payload.model_dump(exclude_none=True))


@surveillance_router.get("/status", summary="Get configured surveillance camera status")
async def surveillance_status(service=Depends(get_surveillance_service), _: dict = Depends(get_current_officer)) -> dict:
    cameras = await service.list_cameras()
    return {"cameras": cameras, "online": sum(item.get("status") == "online" for item in cameras), "total": len(cameras)}


route_routers = (auth_router, officer_router, case_router, sighting_router, match_router, notification_router, analytics_router, map_router, cctv_router, surveillance_router)
