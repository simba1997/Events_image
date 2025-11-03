from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


# Enums
class MediaTypeSchema(str, Enum):
    photo = "photo"
    video = "video"


class ProcessingStatusSchema(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class RSVPStatusSchema(str, Enum):
    yes = "yes"
    no = "no"
    maybe = "maybe"


# ===== Authentication Schemas =====
class OtpLoginRequest(BaseModel):
    phone: Optional[str] = None
    email: Optional[EmailStr] = None

    class Config:
        json_schema_extra = {
            "example": {
                "phone": "+1-555-123-4567"
            }
        }


class OtpVerifyRequest(BaseModel):
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    code: str

    class Config:
        json_schema_extra = {
            "example": {
                "phone": "+1-555-123-4567",
                "code": "123456"
            }
        }


class AuthResponse(BaseModel):
    token: str
    expires_in: int

    class Config:
        json_schema_extra = {
            "example": {
                "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "expires_in": 604800
            }
        }


# ===== Event Schemas =====
class EventInput(BaseModel):
    name: str
    description: Optional[str] = None
    start_time: datetime
    end_time: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Smith Wedding",
                "description": "Beautiful ceremony and reception",
                "start_time": "2024-06-15T14:00:00",
                "end_time": "2024-06-15T23:00:00"
            }
        }


class Event(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    start_time: datetime
    end_time: datetime
    created_at: datetime

    class Config:
        from_attributes = True


# ===== Media Schemas =====
class Media(BaseModel):
    id: str
    url: str
    thumbnail_url: Optional[str] = None
    type: MediaTypeSchema
    uploaded_at: datetime
    uploader_id: str
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    captured_at: Optional[datetime] = None
    processing_status: ProcessingStatusSchema
    face_count: int

    class Config:
        from_attributes = True


class MediaIdList(BaseModel):
    media_ids: List[str]


# ===== Guest Schemas =====
class GuestInput(BaseModel):
    name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    rsvp_status: RSVPStatusSchema

    class Config:
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "email": "john@example.com",
                "phone": "+1-555-987-6543",
                "rsvp_status": "yes"
            }
        }


class Guest(BaseModel):
    id: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    rsvp_status: RSVPStatusSchema
    photo_count: int
    created_at: datetime

    class Config:
        from_attributes = True


# ===== Face Schemas =====
class FaceDetection(BaseModel):
    id: str
    media_id: str
    guest_id: Optional[str] = None
    bounding_box: Optional[str] = None
    confidence: float
    detected_at: datetime
    assigned_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AssignFaceRequest(BaseModel):
    guest_id: str

    class Config:
        json_schema_extra = {
            "example": {
                "guest_id": "guest_123"
            }
        }


# ===== Album Schemas =====
class AlbumInput(BaseModel):
    name: str
    description: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Ceremony",
                "description": "Photos from the wedding ceremony"
            }
        }


class Album(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    media_count: Optional[int] = 0

    class Config:
        from_attributes = True


class AddMediaToAlbumRequest(BaseModel):
    media_ids: List[str]

    class Config:
        json_schema_extra = {
            "example": {
                "media_ids": ["media_1", "media_2", "media_3"]
            }
        }


# ===== Processing Schemas =====
class ProcessingStatusResponse(BaseModel):
    total_media: int
    pending: int
    processing: int
    completed: int
    failed: int
    progress_percentage: float


class ProcessFacesRequest(BaseModel):
    media_ids: Optional[List[str]] = None  # If None, process all unprocessed media


# ===== Batch Operation Schemas =====
class BatchDeleteRequest(BaseModel):
    media_ids: List[str]

    class Config:
        json_schema_extra = {
            "example": {
                "media_ids": ["media_1", "media_2", "media_3"]
            }
        }


class BatchDeleteResponse(BaseModel):
    deleted_count: int
    failed_ids: List[str] = []


# ===== Reference Photo Schemas =====
class ReferencePhoto(BaseModel):
    id: str
    guest_id: str
    file_path: str
    uploaded_at: datetime

    class Config:
        from_attributes = True


# ===== Pagination Schemas =====
class PaginationParams(BaseModel):
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class PaginatedResponse(BaseModel):
    items: List
    total: int
    limit: int
    offset: int
    has_more: bool


# ===== Guest Portal Schemas =====
class GuestPhoto(BaseModel):
    media_id: str
    url: str
    thumbnail_url: Optional[str] = None
    type: MediaTypeSchema
    captured_at: Optional[datetime] = None
    event_name: str


class GuestPhotosResponse(BaseModel):
    photos: List[GuestPhoto]
    total_count: int


# ===== Error Schema =====
class ErrorResponse(BaseModel):
    code: int
    message: str

    class Config:
        json_schema_extra = {
            "example": {
                "code": 404,
                "message": "Event not found"
            }
        }
