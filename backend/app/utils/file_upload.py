import hashlib
import logging
import time
import uuid
from pathlib import Path
from typing import Optional

import httpx
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


def _is_valid_image_bytes(data: bytes, ext: str) -> bool:
    """Validate image magic bytes to prevent spoofed file uploads."""
    if len(data) < 12:
        return False
    if ext in {".jpg", ".jpeg"}:
        return data[:3] == b"\xff\xd8\xff"
    if ext == ".png":
        return data[:8] == b"\x89PNG\r\n\x1a\n"
    if ext == ".gif":
        return data[:6] in (b"GIF87a", b"GIF89a")
    if ext == ".webp":
        return data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


async def _upload_to_cloudinary(content: bytes, filename: str, content_type: str) -> str:
    """Upload validated image bytes to Cloudinary using signed REST upload."""
    settings = get_settings()
    timestamp = str(int(time.time()))
    folder = settings.CLOUDINARY_FOLDER.strip() or "lost-and-found"
    params_to_sign = f"folder={folder}&timestamp={timestamp}{settings.CLOUDINARY_API_SECRET.strip()}"
    signature = hashlib.sha1(params_to_sign.encode("utf-8")).hexdigest()

    upload_url = f"https://api.cloudinary.com/v1_1/{settings.CLOUDINARY_CLOUD_NAME.strip()}/image/upload"
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                upload_url,
                data={
                    "api_key": settings.CLOUDINARY_API_KEY.strip(),
                    "timestamp": timestamp,
                    "folder": folder,
                    "signature": signature,
                },
                files={"file": (filename, content, content_type or "application/octet-stream")},
            )
            resp.raise_for_status()
            body = resp.json()
            secure_url = body.get("secure_url")
            if not secure_url:
                raise RuntimeError("Cloudinary response did not include secure_url.")
            return secure_url
    except Exception as exc:
        logger.error("Cloudinary image upload failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Cloud image upload failed. Please try again shortly.",
        )


async def save_upload_image(file: Optional[UploadFile]) -> Optional[str]:
    """Validate and save an uploaded image to Cloudinary (if configured) or local disk."""
    if file is None or not file.filename:
        return None

    settings = get_settings()
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image format. Allowed formats: JPG, JPEG, PNG, WEBP, GIF.",
        )

    if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image MIME type.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )

    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    if not _is_valid_image_bytes(content, ext):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file contents do not match a valid image file.",
        )

    safe_filename = f"{uuid.uuid4().hex}{ext}"

    if settings.cloudinary_enabled:
        return await _upload_to_cloudinary(
            content,
            safe_filename,
            file.content_type or "image/jpeg",
        )

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    destination = upload_dir / safe_filename
    destination.write_bytes(content)

    return f"/uploads/{safe_filename}"


def delete_upload_image(image_path: Optional[str]) -> None:
    """Safely remove a previously uploaded local image from disk."""
    if not image_path or not image_path.startswith("/uploads/"):
        return
    settings = get_settings()
    filename = Path(image_path).name
    target = Path(settings.UPLOAD_DIR) / filename
    try:
        if target.exists() and target.is_file():
            target.unlink()
    except OSError:
        pass
