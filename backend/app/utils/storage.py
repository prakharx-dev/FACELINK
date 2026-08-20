"""Validated media storage backed by Cloudinary.

Cloudinary is deliberately kept behind this small service so every API module
uses one upload, metadata, and deletion contract.
"""

import asyncio
import hashlib
import mimetypes
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import get_settings

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/webm"}
ALLOWED_EXTENSIONS = {"image/jpeg": {".jpg", ".jpeg"}, "image/png": {".png"}, "image/webp": {".webp"}, "video/mp4": {".mp4"}, "video/quicktime": {".mov"}, "video/webm": {".webm"}}


class CloudinaryService:
    """Upload and delete media without placing binaries in the repository."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _configure(self) -> Any:
        if not self.settings.cloudinary_configured:
            raise RuntimeError("Cloudinary is not configured. Set CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, and CLOUDINARY_API_SECRET.")
        import cloudinary
        import cloudinary.uploader

        cloudinary.config(cloud_name=self.settings.cloudinary_cloud_name, api_key=self.settings.cloudinary_api_key, api_secret=self.settings.cloudinary_api_secret, secure=True)
        return cloudinary.uploader

    async def upload_bytes(self, content: bytes, *, filename: str, mime_type: str, category: str) -> dict[str, Any]:
        """Upload bytes asynchronously through Cloudinary's sync SDK."""
        if not content:
            raise ValueError("Uploaded file is empty")
        if len(content) > self.settings.max_upload_size_bytes:
            raise ValueError(f"File exceeds {self.settings.max_upload_size_mb} MB limit")
        resource_type = "video" if mime_type.startswith("video/") else "image"
        folder_names = {"references": "missing-persons", "sightings": "public-sightings", "cctv": "videos"}
        folder = f"{self.settings.cloudinary_folder}/{folder_names.get(category, category)}"
        digest = hashlib.sha256(content).hexdigest()
        public_id = f"{folder}/{Path(filename or uuid4().hex).stem}-{uuid4().hex[:8]}"

        def upload() -> dict[str, Any]:
            uploader = self._configure()
            return uploader.upload(content, public_id=public_id, folder=None, resource_type=resource_type, overwrite=False, use_filename=False, unique_filename=False)

        try:
            result = await asyncio.to_thread(upload)
        except Exception as exc:
            raise RuntimeError(f"Cloudinary upload failed: {exc}") from exc
        return {"secure_url": result["secure_url"], "public_id": result["public_id"], "resource_type": result.get("resource_type", resource_type), "mime_type": mime_type, "size_bytes": len(content), "sha256": digest, "created_at": datetime.now(timezone.utc)}

    async def save_upload(self, upload: UploadFile, category: str, allowed_types: set[str]) -> dict[str, Any]:
        """Validate an incoming multipart upload and send it to Cloudinary."""
        if upload.content_type not in allowed_types:
            raise ValueError(f"Unsupported file type: {upload.content_type}")
        suffix = Path(upload.filename or "upload").suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS.get(upload.content_type or "", set()):
            raise ValueError("File extension does not match its media type")
        content = await upload.read()
        await upload.close()
        return await self.upload_bytes(content, filename=upload.filename or "upload", mime_type=upload.content_type or "application/octet-stream", category=category)

    async def delete(self, media: dict[str, Any]) -> None:
        """Delete a Cloudinary asset; missing metadata is treated as legacy media."""
        public_id = media.get("public_id")
        if not public_id:
            return
        resource_type = media.get("resource_type", "image")

        def remove() -> None:
            uploader = self._configure()
            uploader.destroy(public_id, resource_type=resource_type, type="upload", invalidate=True)

        try:
            await asyncio.to_thread(remove)
        except Exception as exc:
            raise RuntimeError(f"Cloudinary deletion failed: {exc}") from exc


cloudinary_storage = CloudinaryService()


async def save_upload(upload: UploadFile, category: str, allowed_types: set[str]) -> dict[str, Any]:
    """Compatibility wrapper used by existing routes."""
    return await cloudinary_storage.save_upload(upload, category, allowed_types)
