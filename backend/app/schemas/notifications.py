"""Notification schemas."""

from app.schemas.common import APIModel


class NotificationRead(APIModel):
    is_read: bool = True
