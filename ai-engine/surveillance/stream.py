"""Small stream-source validation helpers for webcam, IP, and RTSP inputs."""

from urllib.parse import urlparse


def validate_source(source: int | str) -> int | str:
    """Validate a local camera index or a network camera URL."""

    if isinstance(source, int) and source >= 0:
        return source
    parsed = urlparse(str(source))
    if parsed.scheme.lower() not in {"rtsp", "http", "https"}:
        raise ValueError("Camera source must be a non-negative index or RTSP/HTTP(S) URL")
    return str(source)

