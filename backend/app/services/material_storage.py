from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from app.models.event_material import EventMaterial


UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "data" / "uploads"


def ensure_upload_root() -> None:
    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)


def build_stored_name(event_id: int, original_name: str) -> str:
    suffix = Path(original_name).suffix
    return f"event-{event_id}-{uuid4().hex}{suffix}"


def material_file_path(stored_name: str) -> Path:
    return UPLOAD_ROOT / stored_name


def save_material_file(event_id: int, original_name: str, content: bytes) -> str:
    ensure_upload_root()
    stored_name = build_stored_name(event_id, original_name)
    material_file_path(stored_name).write_bytes(content)
    return stored_name


def delete_material_file(material: EventMaterial) -> None:
    path = material_file_path(material.stored_name)
    if path.exists():
        path.unlink()
