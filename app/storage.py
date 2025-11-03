import os
import shutil
from pathlib import Path
from typing import Optional
from fastapi import UploadFile
import uuid
from PIL import Image
from datetime import datetime

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")


def ensure_upload_dir():
    """Ensure upload directory exists"""
    Path(UPLOAD_DIR).mkdir(parents=True, exist_ok=True)


def save_uploaded_file(file: UploadFile, event_id: str) -> tuple[str, str, Optional[str]]:
    """
    Save uploaded file to local storage
    Returns: (file_path, url, thumbnail_url)
    """
    ensure_upload_dir()

    # Create event-specific directory
    event_dir = Path(UPLOAD_DIR) / event_id
    event_dir.mkdir(parents=True, exist_ok=True)

    # Generate unique filename
    file_extension = Path(file.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = event_dir / unique_filename

    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Generate URL (relative path)
    url = f"/uploads/{event_id}/{unique_filename}"

    # Generate thumbnail for images
    thumbnail_url = None
    if file.content_type and file.content_type.startswith("image/"):
        thumbnail_url = create_thumbnail(file_path, event_id, unique_filename)

    return str(file_path), url, thumbnail_url


def create_thumbnail(original_path: Path, event_id: str, filename: str) -> str:
    """Create thumbnail for image"""
    try:
        # Create thumbnails directory
        thumb_dir = Path(UPLOAD_DIR) / event_id / "thumbnails"
        thumb_dir.mkdir(parents=True, exist_ok=True)

        # Open and resize image
        with Image.open(original_path) as img:
            img.thumbnail((300, 300))
            thumb_filename = f"thumb_{filename}"
            thumb_path = thumb_dir / thumb_filename
            img.save(thumb_path)

        return f"/uploads/{event_id}/thumbnails/{thumb_filename}"
    except Exception as e:
        print(f"Failed to create thumbnail: {e}")
        return None


def get_image_dimensions(file_path: str) -> tuple[Optional[int], Optional[int]]:
    """Get image dimensions"""
    try:
        with Image.open(file_path) as img:
            return img.size
    except Exception:
        return None, None


def delete_file(file_path: str):
    """Delete file from storage"""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        print(f"Failed to delete file {file_path}: {e}")


def save_reference_photo(file: UploadFile, guest_id: str) -> str:
    """Save reference photo for face recognition"""
    ensure_upload_dir()

    # Create reference photos directory
    ref_dir = Path(UPLOAD_DIR) / "reference_photos" / guest_id
    ref_dir.mkdir(parents=True, exist_ok=True)

    # Generate unique filename
    file_extension = Path(file.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = ref_dir / unique_filename

    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return str(file_path)
