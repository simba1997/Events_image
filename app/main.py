from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form, Query
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
from datetime import datetime, timedelta

from app.database import get_db, init_db
from app.models import User, Event, Media, Guest, Face, ReferencePhoto, Album, ProcessingStatus
from app.schemas import (
    OtpLoginRequest, OtpVerifyRequest, AuthResponse,
    EventInput, Event as EventSchema,
    Media as MediaSchema, MediaIdList,
    GuestInput, Guest as GuestSchema,
    FaceDetection, AssignFaceRequest,
    AlbumInput, Album as AlbumSchema, AddMediaToAlbumRequest,
    ProcessingStatusResponse, ProcessFacesRequest,
    BatchDeleteRequest, BatchDeleteResponse,
    ReferencePhoto as ReferencePhotoSchema,
    GuestPhotosResponse, GuestPhoto,
    ErrorResponse
)
from app.auth import (
    generate_otp, send_otp, create_access_token, get_current_user, verify_otp,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from app.storage import save_uploaded_file, delete_file, save_reference_photo, get_image_dimensions
from app.face_service import (
    process_media_faces, assign_face_to_guest, process_reference_photo, get_processing_status
)

# Initialize FastAPI app
app = FastAPI(
    title="Event Media & Auth API",
    version="1.0.0",
    description="API for wedding photographers with face recognition"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount uploads directory for static file serving
import os
os.makedirs("./uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="./uploads"), name="uploads")

# Initialize database on startup
@app.on_event("startup")
def on_startup():
    init_db()


# ===== Authentication Endpoints =====

@app.post("/auth/login", tags=["Authentication"])
def request_otp(request: OtpLoginRequest, db: Session = Depends(get_db)):
    """Request an OTP via phone or email"""
    if not request.phone and not request.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either phone or email must be provided"
        )

    # Find or create user
    query = db.query(User)
    if request.phone:
        query = query.filter(User.phone == request.phone)
    elif request.email:
        query = query.filter(User.email == request.email)

    user = query.first()

    if not user:
        # Create new user
        user = User(
            id=str(uuid.uuid4()),
            phone=request.phone,
            email=request.email
        )
        db.add(user)

    # Generate and save OTP
    otp_code = generate_otp()
    user.otp_code = otp_code
    user.otp_created_at = datetime.utcnow()
    db.commit()

    # Send OTP (prints to console in dev mode)
    send_otp(phone=request.phone, email=request.email, code=otp_code)

    return {"message": "OTP sent successfully"}


@app.post("/auth/verify", response_model=AuthResponse, tags=["Authentication"])
def verify_otp_endpoint(request: OtpVerifyRequest, db: Session = Depends(get_db)):
    """Verify OTP and issue a JWT bearer token"""
    user = verify_otp(db, request.phone, request.email, request.code)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired OTP"
        )

    # Create access token
    access_token = create_access_token(data={"sub": user.id})

    return AuthResponse(
        token=access_token,
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60  # Convert to seconds
    )


# ===== Event Endpoints =====

@app.get("/events", response_model=List[EventSchema], tags=["Events"])
def list_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all events accessible to the user"""
    events = db.query(Event).filter(Event.owner_id == current_user.id).all()
    return events


@app.post("/events", response_model=EventSchema, status_code=status.HTTP_201_CREATED, tags=["Events"])
def create_event(
    event_input: EventInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new event"""
    event = Event(
        id=str(uuid.uuid4()),
        name=event_input.name,
        description=event_input.description,
        start_time=event_input.start_time,
        end_time=event_input.end_time,
        owner_id=current_user.id
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@app.get("/events/{event_id}", response_model=EventSchema, tags=["Events"])
def get_event(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get details of a single event"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return event


@app.put("/events/{event_id}", response_model=EventSchema, tags=["Events"])
def update_event(
    event_id: str,
    event_input: EventInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update an existing event"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    event.name = event_input.name
    event.description = event_input.description
    event.start_time = event_input.start_time
    event.end_time = event_input.end_time
    db.commit()
    db.refresh(event)
    return event


@app.delete("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Events"])
def delete_event(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete an event"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    db.delete(event)
    db.commit()
    return None


# ===== Media Endpoints =====

@app.get("/events/{event_id}/media/ids", response_model=MediaIdList, tags=["Media"])
def list_media_ids(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List IDs of media assets for an event"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    media = db.query(Media).filter(Media.event_id == event_id).all()
    return MediaIdList(media_ids=[m.id for m in media])


@app.get("/events/{event_id}/media", response_model=List[MediaSchema], tags=["Media"])
def list_media(
    event_id: str,
    guest_id: Optional[str] = Query(None, description="Filter by guest ID"),
    album_id: Optional[str] = Query(None, description="Filter by album ID"),
    unassigned: Optional[bool] = Query(None, description="Show only unassigned faces"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List media metadata for an event with filters"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    query = db.query(Media).filter(Media.event_id == event_id)

    # Apply filters
    if guest_id:
        query = query.join(Media.detected_guests).filter(Guest.id == guest_id)

    if album_id:
        query = query.join(Media.albums).filter(Album.id == album_id)

    if unassigned:
        query = query.join(Media.faces).filter(Face.guest_id.is_(None))

    media = query.offset(offset).limit(limit).all()
    return media


@app.post("/events/{event_id}/media", response_model=MediaSchema, status_code=status.HTTP_201_CREATED, tags=["Media"])
async def upload_media(
    event_id: str,
    file: UploadFile = File(...),
    type: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload a media file to an event"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Save file
    file_path, url, thumbnail_url = save_uploaded_file(file, event_id)

    # Get image dimensions
    width, height = get_image_dimensions(file_path) if type == "photo" else (None, None)

    # Create media record
    media = Media(
        id=str(uuid.uuid4()),
        event_id=event_id,
        url=url,
        thumbnail_url=thumbnail_url,
        type=type,
        uploader_id=current_user.id,
        file_name=file.filename,
        file_size=file.size if hasattr(file, 'size') else None,
        mime_type=file.content_type,
        width=width,
        height=height,
        processing_status=ProcessingStatus.pending
    )
    db.add(media)
    db.commit()
    db.refresh(media)

    # Trigger face processing for photos
    if type == "photo":
        try:
            process_media_faces(db, media.id)
        except Exception as e:
            print(f"Face processing failed: {e}")

    return media


@app.get("/events/{event_id}/media/{media_id}/download", tags=["Media"])
def download_media(
    event_id: str,
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Download the binary content of a media file"""
    media = db.query(Media).filter(Media.id == media_id, Media.event_id == event_id).first()
    if not media:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")

    from fastapi.responses import FileResponse
    file_path = media.url.replace("/uploads/", "./uploads/")
    return FileResponse(file_path)


@app.delete("/events/{event_id}/media/{media_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Media"])
def delete_media(
    event_id: str,
    media_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a media file"""
    media = db.query(Media).filter(Media.id == media_id, Media.event_id == event_id).first()
    if not media:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found")

    event = db.query(Event).filter(Event.id == event_id).first()
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Delete file from storage
    file_path = media.url.replace("/uploads/", "./uploads/")
    delete_file(file_path)

    db.delete(media)
    db.commit()
    return None


# ===== Guest Endpoints =====

@app.get("/events/{event_id}/guests", response_model=List[GuestSchema], tags=["Guests"])
def list_guests(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List guests for an event"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    guests = db.query(Guest).filter(Guest.event_id == event_id).all()
    return guests


@app.post("/events/{event_id}/guests", response_model=GuestSchema, status_code=status.HTTP_201_CREATED, tags=["Guests"])
def add_guest(
    event_id: str,
    guest_input: GuestInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a guest to an event"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    guest = Guest(
        id=str(uuid.uuid4()),
        event_id=event_id,
        name=guest_input.name,
        email=guest_input.email,
        phone=guest_input.phone,
        rsvp_status=guest_input.rsvp_status
    )
    db.add(guest)
    db.commit()
    db.refresh(guest)
    return guest


@app.get("/events/{event_id}/guests/{guest_id}", response_model=GuestSchema, tags=["Guests"])
def get_guest(
    event_id: str,
    guest_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get details of a single guest"""
    guest = db.query(Guest).filter(Guest.id == guest_id, Guest.event_id == event_id).first()
    if not guest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")

    event = db.query(Event).filter(Event.id == event_id).first()
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return guest


@app.put("/events/{event_id}/guests/{guest_id}", response_model=GuestSchema, tags=["Guests"])
def update_guest(
    event_id: str,
    guest_id: str,
    guest_input: GuestInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update guest information"""
    guest = db.query(Guest).filter(Guest.id == guest_id, Guest.event_id == event_id).first()
    if not guest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")

    event = db.query(Event).filter(Event.id == event_id).first()
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    guest.name = guest_input.name
    guest.email = guest_input.email
    guest.phone = guest_input.phone
    guest.rsvp_status = guest_input.rsvp_status
    db.commit()
    db.refresh(guest)
    return guest


@app.delete("/events/{event_id}/guests/{guest_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Guests"])
def delete_guest(
    event_id: str,
    guest_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Remove a guest from an event"""
    guest = db.query(Guest).filter(Guest.id == guest_id, Guest.event_id == event_id).first()
    if not guest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")

    event = db.query(Event).filter(Event.id == event_id).first()
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    db.delete(guest)
    db.commit()
    return None


# ===== Face Management Endpoints =====

@app.get("/events/{event_id}/faces", response_model=List[FaceDetection], tags=["Faces"])
def list_faces(
    event_id: str,
    unassigned_only: bool = Query(False, description="Show only unassigned faces"),
    guest_id: Optional[str] = Query(None, description="Filter by guest ID"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all detected faces for an event"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    query = db.query(Face).join(Media).filter(Media.event_id == event_id)

    if unassigned_only:
        query = query.filter(Face.guest_id.is_(None))

    if guest_id:
        query = query.filter(Face.guest_id == guest_id)

    faces = query.offset(offset).limit(limit).all()
    return faces


@app.post("/events/{event_id}/faces/{face_id}/assign", response_model=FaceDetection, tags=["Faces"])
def assign_face(
    event_id: str,
    face_id: str,
    request: AssignFaceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Assign a detected face to a guest"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    success = assign_face_to_guest(db, face_id, request.guest_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to assign face")

    face = db.query(Face).filter(Face.id == face_id).first()
    return face


@app.post("/events/{event_id}/process-faces", tags=["Faces"])
def process_faces(
    event_id: str,
    request: ProcessFacesRequest = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Trigger face detection for event media"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Get media to process
    query = db.query(Media).filter(Media.event_id == event_id, Media.type == "photo")

    if request and request.media_ids:
        query = query.filter(Media.id.in_(request.media_ids))
    else:
        query = query.filter(Media.processing_status == ProcessingStatus.pending)

    media_list = query.all()

    processed_count = 0
    for media in media_list:
        try:
            process_media_faces(db, media.id)
            processed_count += 1
        except Exception as e:
            print(f"Failed to process media {media.id}: {e}")

    return {"message": f"Processed {processed_count} media files", "count": processed_count}


@app.get("/events/{event_id}/processing-status", response_model=ProcessingStatusResponse, tags=["Faces"])
def get_event_processing_status(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get face processing status for an event"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    status_data = get_processing_status(db, event_id)
    return ProcessingStatusResponse(**status_data)


@app.post("/events/{event_id}/guests/{guest_id}/reference-photos", response_model=ReferencePhotoSchema, status_code=status.HTTP_201_CREATED, tags=["Faces"])
async def upload_reference_photo(
    event_id: str,
    guest_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload a reference photo for a guest (for face recognition training)"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    guest = db.query(Guest).filter(Guest.id == guest_id, Guest.event_id == event_id).first()
    if not guest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")

    # Save reference photo
    file_path = save_reference_photo(file, guest_id)

    # Create reference photo record
    ref_photo = ReferencePhoto(
        id=str(uuid.uuid4()),
        guest_id=guest_id,
        file_path=file_path
    )
    db.add(ref_photo)
    db.commit()
    db.refresh(ref_photo)

    # Process face encoding
    process_reference_photo(db, ref_photo.id)

    return ref_photo


# ===== Album Endpoints =====

@app.get("/events/{event_id}/albums", response_model=List[AlbumSchema], tags=["Albums"])
def list_albums(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all albums for an event"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    albums = db.query(Album).filter(Album.event_id == event_id).all()

    # Add media count to each album
    result = []
    for album in albums:
        album_dict = AlbumSchema.model_validate(album).model_dump()
        album_dict["media_count"] = len(album.media_items)
        result.append(AlbumSchema(**album_dict))

    return result


@app.post("/events/{event_id}/albums", response_model=AlbumSchema, status_code=status.HTTP_201_CREATED, tags=["Albums"])
def create_album(
    event_id: str,
    album_input: AlbumInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new album"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    album = Album(
        id=str(uuid.uuid4()),
        event_id=event_id,
        name=album_input.name,
        description=album_input.description
    )
    db.add(album)
    db.commit()
    db.refresh(album)

    album_dict = AlbumSchema.model_validate(album).model_dump()
    album_dict["media_count"] = 0
    return AlbumSchema(**album_dict)


@app.put("/events/{event_id}/albums/{album_id}", response_model=AlbumSchema, tags=["Albums"])
def update_album(
    event_id: str,
    album_id: str,
    album_input: AlbumInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update an album"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    album = db.query(Album).filter(Album.id == album_id, Album.event_id == event_id).first()
    if not album:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Album not found")

    album.name = album_input.name
    album.description = album_input.description
    album.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(album)

    album_dict = AlbumSchema.model_validate(album).model_dump()
    album_dict["media_count"] = len(album.media_items)
    return AlbumSchema(**album_dict)


@app.delete("/events/{event_id}/albums/{album_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Albums"])
def delete_album(
    event_id: str,
    album_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete an album"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    album = db.query(Album).filter(Album.id == album_id, Album.event_id == event_id).first()
    if not album:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Album not found")

    db.delete(album)
    db.commit()
    return None


@app.post("/events/{event_id}/albums/{album_id}/media", tags=["Albums"])
def add_media_to_album(
    event_id: str,
    album_id: str,
    request: AddMediaToAlbumRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add media files to an album"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    album = db.query(Album).filter(Album.id == album_id, Album.event_id == event_id).first()
    if not album:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Album not found")

    # Add media to album
    added_count = 0
    for media_id in request.media_ids:
        media = db.query(Media).filter(Media.id == media_id, Media.event_id == event_id).first()
        if media and media not in album.media_items:
            album.media_items.append(media)
            added_count += 1

    album.updated_at = datetime.utcnow()
    db.commit()

    return {"message": f"Added {added_count} media files to album", "count": added_count}


# ===== Batch Operations =====

@app.post("/events/{event_id}/media/batch-upload", tags=["Batch Operations"])
async def batch_upload_media(
    event_id: str,
    files: List[UploadFile] = File(...),
    type: str = Form("photo"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload multiple media files at once"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    uploaded_media = []
    for file in files:
        try:
            # Save file
            file_path, url, thumbnail_url = save_uploaded_file(file, event_id)

            # Get image dimensions
            width, height = get_image_dimensions(file_path) if type == "photo" else (None, None)

            # Create media record
            media = Media(
                id=str(uuid.uuid4()),
                event_id=event_id,
                url=url,
                thumbnail_url=thumbnail_url,
                type=type,
                uploader_id=current_user.id,
                file_name=file.filename,
                file_size=file.size if hasattr(file, 'size') else None,
                mime_type=file.content_type,
                width=width,
                height=height,
                processing_status=ProcessingStatus.pending
            )
            db.add(media)
            uploaded_media.append(media)
        except Exception as e:
            print(f"Failed to upload {file.filename}: {e}")

    db.commit()

    # Trigger face processing for photos in background
    for media in uploaded_media:
        if media.type == "photo":
            try:
                process_media_faces(db, media.id)
            except Exception as e:
                print(f"Face processing failed for {media.id}: {e}")

    return {
        "message": f"Uploaded {len(uploaded_media)} files",
        "count": len(uploaded_media),
        "media_ids": [m.id for m in uploaded_media]
    }


@app.post("/events/{event_id}/media/batch-delete", response_model=BatchDeleteResponse, tags=["Batch Operations"])
def batch_delete_media(
    event_id: str,
    request: BatchDeleteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete multiple media files at once"""
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    deleted_count = 0
    failed_ids = []

    for media_id in request.media_ids:
        media = db.query(Media).filter(Media.id == media_id, Media.event_id == event_id).first()
        if media:
            try:
                # Delete file from storage
                file_path = media.url.replace("/uploads/", "./uploads/")
                delete_file(file_path)

                db.delete(media)
                deleted_count += 1
            except Exception as e:
                print(f"Failed to delete media {media_id}: {e}")
                failed_ids.append(media_id)
        else:
            failed_ids.append(media_id)

    db.commit()

    return BatchDeleteResponse(deleted_count=deleted_count, failed_ids=failed_ids)


# ===== Guest Portal Endpoints =====

@app.get("/guest-portal/my-photos", response_model=GuestPhotosResponse, tags=["Guest Portal"])
def get_my_photos(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all photos where the current user (guest) appears"""
    # Find guest records for this user (by phone or email)
    guests = db.query(Guest).filter(
        (Guest.phone == current_user.phone) | (Guest.email == current_user.email)
    ).all()

    if not guests:
        return GuestPhotosResponse(photos=[], total_count=0)

    # Get all media where these guests appear
    all_photos = []
    seen_media_ids = set()

    for guest in guests:
        for media in guest.media_appearances:
            if media.id not in seen_media_ids:
                seen_media_ids.add(media.id)
                event = db.query(Event).filter(Event.id == media.event_id).first()
                guest_photo = GuestPhoto(
                    media_id=media.id,
                    url=media.url,
                    thumbnail_url=media.thumbnail_url,
                    type=media.type,
                    captured_at=media.captured_at,
                    event_name=event.name if event else "Unknown Event"
                )
                all_photos.append(guest_photo)

    # Apply pagination
    total_count = len(all_photos)
    paginated_photos = all_photos[offset:offset + limit]

    return GuestPhotosResponse(photos=paginated_photos, total_count=total_count)


@app.get("/guest-portal/events", response_model=List[EventSchema], tags=["Guest Portal"])
def get_guest_events(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all events where the current user is a guest"""
    guests = db.query(Guest).filter(
        (Guest.phone == current_user.phone) | (Guest.email == current_user.email)
    ).all()

    events = []
    seen_event_ids = set()

    for guest in guests:
        if guest.event_id not in seen_event_ids:
            seen_event_ids.add(guest.event_id)
            event = db.query(Event).filter(Event.id == guest.event_id).first()
            if event:
                events.append(event)

    return events


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
