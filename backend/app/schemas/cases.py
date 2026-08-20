"""Missing-person case schemas."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import APIModel


class Location(BaseModel):
    type: str = "Point"
    coordinates: tuple[float, float] | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None

    @field_validator("coordinates")
    @classmethod
    def validate_coordinates(cls, value: tuple[float, float] | None) -> tuple[float, float] | None:
        if value is None:
            return value
        longitude, latitude = value
        if not -180 <= longitude <= 180 or not -90 <= latitude <= 90:
            raise ValueError("coordinates must be [longitude, latitude]")
        return value


class PersonDetails(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    middle_name: str | None = None
    last_name: str = Field(min_length=1, max_length=80)
    date_of_birth: datetime | None = None
    gender: str | None = None
    height_cm: float | None = Field(default=None, ge=20, le=250)
    weight_kg: float | None = Field(default=None, ge=1, le=500)
    eye_color: str | None = None
    hair_color: str | None = None
    identifying_features: str | None = None


class Guardian(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    relationship: str = Field(min_length=1, max_length=80)
    phone: str | None = None
    email: str | None = None


class LastSeen(BaseModel):
    at: datetime
    description: str = Field(min_length=1, max_length=2000)
    location: Location


class Medical(BaseModel):
    conditions: list[str] = Field(default_factory=list)
    medications: list[str] = Field(default_factory=list)
    notes: str | None = None


class ReferenceImage(BaseModel):
    path: str | None = None  # Legacy local-storage field; new records use secure_url.
    secure_url: str | None = None
    public_id: str | None = None
    resource_type: str = "image"
    mime_type: str
    sha256: str
    size_bytes: int | None = None
    created_at: datetime | None = None
    uploaded_at: datetime | None = None
    embedding_id: str | None = None


class MissingPersonCreate(APIModel):
    person: PersonDetails
    guardian: Guardian
    last_seen: LastSeen
    medical: Medical = Medical()
    reference_images: list[ReferenceImage] = Field(min_length=1)
    status: str = "active"
    priority: str = "medium"
    assigned_officer_id: str | None = None


class MissingPersonUpdate(APIModel):
    person: PersonDetails | None = None
    guardian: Guardian | None = None
    last_seen: LastSeen | None = None
    medical: Medical | None = None
    status: str | None = None
    priority: str | None = None
    assigned_officer_id: str | None = None


class StatusUpdate(APIModel):
    status: str = Field(pattern="^(active|under_review|found|closed|archived)$")
