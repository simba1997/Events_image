try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    print("⚠️  face_recognition not available - face detection features disabled")

import json
import numpy as np
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models import Media, Face, Guest, ReferencePhoto, ProcessingStatus
import uuid


def detect_faces_in_image(image_path: str) -> List[Tuple[dict, list]]:
    """
    Detect faces in an image
    Returns: List of (bounding_box, face_encoding) tuples
    """
    if not FACE_RECOGNITION_AVAILABLE:
        print("Face recognition not available")
        return []

    try:
        # Load image
        image = face_recognition.load_image_file(image_path)

        # Find face locations and encodings
        face_locations = face_recognition.face_locations(image)
        face_encodings = face_recognition.face_encodings(image, face_locations)

        results = []
        for location, encoding in zip(face_locations, face_encodings):
            # Convert location to dict (top, right, bottom, left)
            top, right, bottom, left = location
            bounding_box = {
                "top": top,
                "right": right,
                "bottom": bottom,
                "left": left
            }
            results.append((bounding_box, encoding.tolist()))

        return results

    except Exception as e:
        print(f"Error detecting faces in {image_path}: {e}")
        return []


def process_media_faces(db: Session, media_id: str):
    """Process faces in a media file"""
    media = db.query(Media).filter(Media.id == media_id).first()
    if not media:
        return

    # Update status to processing
    media.processing_status = ProcessingStatus.processing
    db.commit()

    try:
        # Get file path from URL
        file_path = media.url.replace("/uploads/", "./uploads/")

        # Detect faces
        detected_faces = detect_faces_in_image(file_path)

        # Clear existing faces for this media
        db.query(Face).filter(Face.media_id == media_id).delete()

        # Create Face records
        for bounding_box, encoding in detected_faces:
            face = Face(
                id=str(uuid.uuid4()),
                media_id=media_id,
                bounding_box=json.dumps(bounding_box),
                face_encoding=json.dumps(encoding),
                confidence=0.9  # Default confidence
            )
            db.add(face)

        # Update media
        media.face_count = len(detected_faces)
        media.processing_status = ProcessingStatus.completed
        db.commit()

        # Try to auto-match faces with guests
        auto_match_faces(db, media.event_id)

    except Exception as e:
        print(f"Error processing faces for media {media_id}: {e}")
        media.processing_status = ProcessingStatus.failed
        db.commit()


def auto_match_faces(db: Session, event_id: str):
    """
    Automatically match unassigned faces with guests who have reference photos
    """
    # Get all guests with reference photos for this event
    guests = db.query(Guest).filter(Guest.event_id == event_id).all()

    # Get reference encodings for each guest
    guest_encodings = {}
    for guest in guests:
        ref_photos = db.query(ReferencePhoto).filter(ReferencePhoto.guest_id == guest.id).all()
        encodings = []
        for ref in ref_photos:
            if ref.face_encoding:
                encodings.append(np.array(json.loads(ref.face_encoding)))
        if encodings:
            guest_encodings[guest.id] = encodings

    # Get unassigned faces in this event
    unassigned_faces = (
        db.query(Face)
        .join(Media)
        .filter(Media.event_id == event_id, Face.guest_id.is_(None))
        .all()
    )

    for face in unassigned_faces:
        if not face.face_encoding:
            continue

        face_enc = np.array(json.loads(face.face_encoding))

        # Compare with each guest's reference photos
        best_match_guest_id = None
        best_match_distance = float('inf')

        for guest_id, ref_encodings in guest_encodings.items():
            distances = face_recognition.face_distance(ref_encodings, face_enc)
            min_distance = float(np.min(distances))

            if min_distance < best_match_distance and min_distance < 0.6:  # Threshold
                best_match_distance = min_distance
                best_match_guest_id = guest_id

        # Assign face to guest if match found
        if best_match_guest_id:
            assign_face_to_guest(db, face.id, best_match_guest_id)


def assign_face_to_guest(db: Session, face_id: str, guest_id: str):
    """Assign a detected face to a guest"""
    face = db.query(Face).filter(Face.id == face_id).first()
    if not face:
        return False

    guest = db.query(Guest).filter(Guest.id == guest_id).first()
    if not guest:
        return False

    # Assign face
    face.guest_id = guest_id
    from datetime import datetime
    face.assigned_at = datetime.utcnow()

    # Update media-guest association
    media = db.query(Media).filter(Media.id == face.media_id).first()
    if media and guest not in media.detected_guests:
        media.detected_guests.append(guest)

    # Update guest photo count
    guest.photo_count = len(guest.media_appearances)

    db.commit()
    return True


def process_reference_photo(db: Session, reference_photo_id: str):
    """Extract face encoding from reference photo"""
    ref_photo = db.query(ReferencePhoto).filter(ReferencePhoto.id == reference_photo_id).first()
    if not ref_photo:
        return

    try:
        # Detect face in reference photo
        detected_faces = detect_faces_in_image(ref_photo.file_path)

        if detected_faces:
            # Use the first face found
            _, encoding = detected_faces[0]
            ref_photo.face_encoding = json.dumps(encoding)
            db.commit()

            # Trigger auto-matching for this guest's event
            guest = db.query(Guest).filter(Guest.id == ref_photo.guest_id).first()
            if guest:
                auto_match_faces(db, guest.event_id)

    except Exception as e:
        print(f"Error processing reference photo {reference_photo_id}: {e}")


def get_processing_status(db: Session, event_id: str) -> dict:
    """Get face processing status for an event"""
    media_list = db.query(Media).filter(Media.event_id == event_id).all()

    total = len(media_list)
    pending = sum(1 for m in media_list if m.processing_status == ProcessingStatus.pending)
    processing = sum(1 for m in media_list if m.processing_status == ProcessingStatus.processing)
    completed = sum(1 for m in media_list if m.processing_status == ProcessingStatus.completed)
    failed = sum(1 for m in media_list if m.processing_status == ProcessingStatus.failed)

    progress_percentage = (completed / total * 100) if total > 0 else 0

    return {
        "total_media": total,
        "pending": pending,
        "processing": processing,
        "completed": completed,
        "failed": failed,
        "progress_percentage": round(progress_percentage, 2)
    }
