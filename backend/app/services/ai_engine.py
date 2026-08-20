"""Async client for the independent FaceLink AI Engine service."""

from typing import Any

import httpx


class AIEngineClient:
    """Call AI Engine HTTP endpoints without coupling it to MongoDB code."""

    def __init__(self, base_url: str, storage_root: str | Any | None = None, timeout: float = 60.0, api_key: str = "") -> None:
        """Accept the legacy storage_root argument while keeping the modern signature.

        Older code still passed (base_url, storage_root, timeout, api_key); newer code
        passes (base_url, timeout=..., api_key=...). This adapter keeps both working.
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.storage_root = storage_root

    async def register_person(self, person_id: str, reference_media: list[dict[str, Any]]) -> list[str]:
        """Register all available reference files and return embedding IDs."""

        files: list[tuple[str, tuple[str, bytes, str]]] = []
        async with httpx.AsyncClient(timeout=self.timeout) as downloader:
            for media in reference_media:
                content, filename = await self._read_media(media, downloader)
                if content:
                    files.append(("images", (filename, content, str(media.get("mime_type", "image/jpeg")))))
        if not files:
            return []
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout, headers=self._headers()) as client:
            response = await client.post(f"/v1/persons/{person_id}/references", files=files)
            response.raise_for_status()
            return list(response.json().get("embedding_ids", []))

    async def recognize_media(self, media: dict[str, Any]) -> dict[str, Any]:
        """Recognize one stored image or video and return the engine response."""

        mime_type = str(media.get("mime_type", ""))
        endpoint = "/v1/recognize/video" if mime_type.startswith("video/") else "/v1/recognize/image"
        async with httpx.AsyncClient(timeout=self.timeout) as downloader:
            content, filename = await self._read_media(media, downloader)
        if not content:
            return {"status": "skipped", "reason": "stored media file is unavailable"}
        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout, headers=self._headers()) as client:
            response = await client.post(endpoint, files={"file": (filename, content, mime_type or "application/octet-stream")})
            response.raise_for_status()
            return response.json()

    async def _read_media(self, media: dict[str, Any], client: httpx.AsyncClient) -> tuple[bytes | None, str]:
        """Download Cloudinary media for the AI Engine request."""
        secure_url = media.get("secure_url")
        if secure_url:
            response = await client.get(str(secure_url))
            response.raise_for_status()
            return response.content, str(secure_url).split("/")[-1] or "media"
        return None, "media"

    async def recognize_bytes(self, payload: bytes, filename: str, mime_type: str = "image/jpeg") -> dict[str, Any]:
        """Recognize faces from an in-memory surveillance frame."""

        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout, headers=self._headers()) as client:
            response = await client.post("/v1/recognize/image", files={"file": (filename, payload, mime_type)})
            response.raise_for_status()
            return response.json()

    async def recognize_tracked(self, camera_id: str, payload: bytes, filename: str = "surveillance.jpg") -> dict[str, Any]:
        """Send a frame to the AI Engine's stateful per-camera tracker."""

        async with httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout, headers=self._headers()) as client:
            response = await client.post(f"/v1/recognize/tracked/{camera_id}", files={"file": (filename, payload, "image/jpeg")})
            response.raise_for_status()
            return response.json()

    def _headers(self) -> dict[str, str]:
        return {"X-AI-Engine-Key": self.api_key} if self.api_key else {}
