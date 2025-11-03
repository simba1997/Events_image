from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, Float, Enum as SQLEnum, Table
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base


# Enums
class MediaType(str, enum.Enum):
    photo = "photo"
    video = "video"


class ProcessingStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class RSVPStatus(str, enum.Enum):
    yes = "yes"
    no = "no"
    maybe = "maybe"


# Association table for media-guest (many-to-many through faces)
media_guest_association = Table(
    'media_guest_association',
    Base.metadata,
    Column('media_id', String, ForeignKey('media.id')),
    Column('guest_id', String, ForeignKey('guests.id'))
)

# Association table for album-media (many-to-many)
album_media_association = Table(
    'album_media_association',
    Base.metadata,
    Column('album_id', String, ForeignKey('albums.id')),
    Column('media_id', String, ForeignKey('media.id'))
)


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    phone = Column(String, unique=True, nullable=True, index=True)
    email = Column(String, unique=True, nullable=True, index=True)
    name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # OTP fields
    otp_code = Column(String, nullable=True)
    otp_created_at = Column(DateTime, nullable=True)

    # Relationships
    events = relationship("Event", back_populates="owner")


class Event(Base):
    __tablename__ = "events"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    owner_id = Column(String, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    owner = relationship("User", back_populates="events")
    media = relationship("Media", back_populates="event", cascade="all, delete-orphan")
    guests = relationship("Guest", back_populates="event", cascade="all, delete-orphan")
    albums = relationship("Album", back_populates="event", cascade="all, delete-orphan")


class Media(Base):
    __tablename__ = "media"

    id = Column(String, primary_key=True)
    event_id = Column(String, ForeignKey("events.id"), nullable=False)
    url = Column(String, nullable=False)
    thumbnail_url = Column(String, nullable=True)
    type = Column(SQLEnum(MediaType), nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    uploader_id = Column(String, ForeignKey("users.id"))

    # Additional metadata
    file_name = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)
    mime_type = Column(String, nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    captured_at = Column(DateTime, nullable=True)

    # Face recognition fields
    processing_status = Column(SQLEnum(ProcessingStatus), default=ProcessingStatus.pending)
    face_count = Column(Integer, default=0)

    # Relationships
    event = relationship("Event", back_populates="media")
    uploader = relationship("User")
    faces = relationship("Face", back_populates="media", cascade="all, delete-orphan")
    detected_guests = relationship("Guest", secondary=media_guest_association, back_populates="media_appearances")
    albums = relationship("Album", secondary=album_media_association, back_populates="media_items")


class Guest(Base):
    __tablename__ = "guests"

    id = Column(String, primary_key=True)
    event_id = Column(String, ForeignKey("events.id"), nullable=False)
    name = Column(String, nullable=False)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    rsvp_status = Column(SQLEnum(RSVPStatus), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Face recognition
    photo_count = Column(Integer, default=0)

    # Relationships
    event = relationship("Event", back_populates="guests")
    faces = relationship("Face", back_populates="guest", cascade="all, delete-orphan")
    reference_photos = relationship("ReferencePhoto", back_populates="guest", cascade="all, delete-orphan")
    media_appearances = relationship("Media", secondary=media_guest_association, back_populates="detected_guests")


class Face(Base):
    __tablename__ = "faces"

    id = Column(String, primary_key=True)
    media_id = Column(String, ForeignKey("media.id"), nullable=False)
    guest_id = Column(String, ForeignKey("guests.id"), nullable=True)  # Nullable until assigned

    # Face detection data
    bounding_box = Column(Text, nullable=True)  # JSON: {top, right, bottom, left}
    face_encoding = Column(Text, nullable=True)  # JSON array of face embedding
    confidence = Column(Float, default=0.0)

    # Timestamps
    detected_at = Column(DateTime, default=datetime.utcnow)
    assigned_at = Column(DateTime, nullable=True)

    # Relationships
    media = relationship("Media", back_populates="faces")
    guest = relationship("Guest", back_populates="faces")


class ReferencePhoto(Base):
    __tablename__ = "reference_photos"

    id = Column(String, primary_key=True)
    guest_id = Column(String, ForeignKey("guests.id"), nullable=False)
    file_path = Column(String, nullable=False)
    face_encoding = Column(Text, nullable=True)  # JSON array of face embedding
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    guest = relationship("Guest", back_populates="reference_photos")


class Album(Base):
    __tablename__ = "albums"

    id = Column(String, primary_key=True)
    event_id = Column(String, ForeignKey("events.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    event = relationship("Event", back_populates="albums")
    media_items = relationship("Media", secondary=album_media_association, back_populates="albums")
