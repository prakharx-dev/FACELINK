"""FaceLink FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from logging import getLogger

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import route_routers, system_router
from app.core.config import get_settings
from app.core.database import close_mongodb, connect_to_mongodb
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging

logger = getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    await connect_to_mongodb()
    logger.info("Connected to MongoDB database '%s'", settings.mongodb_database)
    try:
        yield
    finally:
        await close_mongodb()
        logger.info("MongoDB connection closed")


app = FastAPI(title=settings.app_name, version="1.0.0", description="FaceLink missing-person identification platform API", docs_url="/docs", redoc_url="/redoc", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])
register_exception_handlers(app)


@app.middleware("http")
async def request_logging(request: Request, call_next):
    import time
    started = time.perf_counter()
    response = await call_next(request)
    logger.info("%s %s -> %s in %.1fms", request.method, request.url.path, response.status_code, (time.perf_counter() - started) * 1000)
    return response


@app.get("/", tags=["System"])
async def root() -> dict[str, str]:
    return {"name": "FaceLink API", "docs": "/docs", "status": "ok"}


app.include_router(system_router)
for router in route_routers:
    app.include_router(router, prefix="/api/v1")


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled backend exception: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
