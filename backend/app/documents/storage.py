"""Safe upload storage: type, size, magic-byte checks and non-guessable names."""
from __future__ import annotations

import hashlib
import os
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
ALLOWED_CONTENT_TYPES = {"application/pdf", "image/jpeg", "image/png", "application/octet-stream"}
MAX_FILENAME_LENGTH = 180


class UploadValidationError(ValueError):
    """Raised when an uploaded file fails a safety check."""


@dataclass
class StoredUpload:
    safe_filename: str
    storage_path: str
    sha256: str
    file_size: int
    content_type: str
    extension: str


def sanitize_original_filename(filename: str) -> str:
    name = (filename or "upload").replace("\\", "/").split("/")[-1]
    name = "".join(ch for ch in name if ch.isprintable() and ch not in '<>:"|?*')
    name = re.sub(r"\s+", " ", name).strip().strip(".")
    if not name:
        name = "upload"
    if len(name) > MAX_FILENAME_LENGTH:
        stem, dot, ext = name.rpartition(".")
        name = (stem[: MAX_FILENAME_LENGTH - len(ext) - 8] + "…." + ext) if dot else name[:MAX_FILENAME_LENGTH]
    return name


def _detect_type(data: bytes) -> str | None:
    if data[:5] == b"%PDF-":
        return "application/pdf"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    return None


def validate_upload_bytes(data: bytes, filename: str, content_type: str | None) -> tuple[str, str]:
    settings = get_settings()
    if not data:
        raise UploadValidationError("The uploaded file is empty.")
    if len(data) > settings.max_upload_bytes:
        raise UploadValidationError(f"File is larger than the {settings.max_upload_mb} MB limit.")
    clean_name = sanitize_original_filename(filename)
    extension = Path(clean_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise UploadValidationError("Only PDF, JPG and PNG files are accepted.")
    detected = _detect_type(data)
    if detected is None:
        raise UploadValidationError("File content is not a valid PDF, JPG or PNG.")
    if extension == ".pdf" and detected != "application/pdf":
        raise UploadValidationError("The file extension does not match its content.")
    if extension in {".jpg", ".jpeg"} and detected != "image/jpeg":
        raise UploadValidationError("The file extension does not match its content.")
    if extension == ".png" and detected != "image/png":
        raise UploadValidationError("The file extension does not match its content.")
    declared = (content_type or "application/octet-stream").split(";")[0].strip().lower()
    if declared not in ALLOWED_CONTENT_TYPES:
        raise UploadValidationError("Unsupported content type. Upload a PDF, JPG or PNG.")
    if declared != "application/octet-stream" and declared != detected:
        raise UploadValidationError("Declared content type does not match the file content.")
    return clean_name, detected


def store_upload(data: bytes, filename: str, content_type: str | None) -> StoredUpload:
    clean_name, detected = validate_upload_bytes(data, filename, content_type)
    extension = Path(clean_name).suffix.lower()
    upload_root = get_settings().resolved_upload_dir
    upload_root.mkdir(parents=True, exist_ok=True)
    safe_filename = f"{uuid.uuid4().hex}{extension}"
    target = (upload_root / safe_filename).resolve()
    try:
        target.relative_to(upload_root.resolve())
    except ValueError as exc:  # pragma: no cover - defensive
        raise UploadValidationError("Unsafe upload path.") from exc
    target.write_bytes(data)
    try:
        os.chmod(target, 0o600)
    except OSError:
        pass
    return StoredUpload(
        safe_filename=safe_filename,
        storage_path=str(target),
        sha256=hashlib.sha256(data).hexdigest(),
        file_size=len(data),
        content_type=detected,
        extension=extension,
    )


def read_stored_file(storage_path: str) -> bytes:
    root = get_settings().resolved_upload_dir.resolve()
    target = Path(storage_path).resolve()
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise UploadValidationError("Stored path is outside the upload directory.") from exc
    if not target.exists():
        raise FileNotFoundError("Stored document file is missing.")
    return target.read_bytes()


def delete_stored_file(storage_path: str) -> None:
    try:
        root = get_settings().resolved_upload_dir.resolve()
        target = Path(storage_path).resolve()
        target.relative_to(root)
        target.unlink(missing_ok=True)
    except (ValueError, OSError):
        return
