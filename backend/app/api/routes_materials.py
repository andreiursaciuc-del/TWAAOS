from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_organizer
from app.db.session import get_db
from app.models.event import Event
from app.models.event_material import EventMaterial
from app.models.user import User, UserRole
from app.schemas.material import EventMaterialRead
from app.services.material_storage import delete_material_file, material_file_path, save_material_file

router = APIRouter()

ALLOWED_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".ppt", ".pptx", ".doc", ".docx"}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024


def get_manageable_event_or_404(event_id: int, current_user: User, db: Session) -> Event:
    event = db.scalar(select(Event).where(Event.id == event_id))
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    if current_user.role != UserRole.ADMIN and event.organizer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can manage materials only for your own events.",
        )
    return event


def to_material_read(material: EventMaterial) -> EventMaterialRead:
    return EventMaterialRead(
        id=material.id,
        event_id=material.event_id,
        file_name=material.file_name,
        content_type=material.content_type,
        file_size=material.file_size,
        uploaded_at=material.uploaded_at,
        download_url=f"/api/events/{material.event_id}/materials/{material.id}/download",
    )


@router.get("/events/{event_id}/materials", response_model=list[EventMaterialRead])
def list_event_materials(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> list[EventMaterialRead]:
    get_manageable_event_or_404(event_id, current_user, db)
    materials = list(
        db.scalars(
            select(EventMaterial)
            .where(EventMaterial.event_id == event_id)
            .order_by(EventMaterial.uploaded_at.desc(), EventMaterial.id.desc())
        ).all()
    )
    return [to_material_read(material) for material in materials]


@router.post("/events/{event_id}/materials", response_model=EventMaterialRead, status_code=status.HTTP_201_CREATED)
async def upload_event_material(
    event_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> EventMaterialRead:
    get_manageable_event_or_404(event_id, current_user, db)
    original_name = file.filename or "material"
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed: PDF, images, PPT/PPTX, DOC/DOCX.",
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file exceeds the 10 MB limit.",
        )

    stored_name = save_material_file(event_id, original_name, content)
    material = EventMaterial(
        event_id=event_id,
        file_name=original_name,
        stored_name=stored_name,
        content_type=file.content_type,
        file_size=len(content),
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return to_material_read(material)


@router.get("/events/{event_id}/materials/{material_id}/download")
def download_event_material(
    event_id: int,
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> FileResponse:
    get_manageable_event_or_404(event_id, current_user, db)
    material = db.scalar(
        select(EventMaterial).where(EventMaterial.id == material_id, EventMaterial.event_id == event_id)
    )
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found.")

    path = material_file_path(material.stored_name)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.")

    return FileResponse(path, filename=material.file_name, media_type=material.content_type or "application/octet-stream")


@router.delete(
    "/events/{event_id}/materials/{material_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_event_material(
    event_id: int,
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_organizer),
) -> Response:
    get_manageable_event_or_404(event_id, current_user, db)
    material = db.scalar(
        select(EventMaterial).where(EventMaterial.id == material_id, EventMaterial.event_id == event_id)
    )
    if material is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found.")

    delete_material_file(material)
    db.delete(material)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
