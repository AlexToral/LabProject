"""Upload and retrieve private study images through the API."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Image, Study
from app.schemas.images import Angle, Modality
from app.schemas.studies import ImageRead
from app.services import storage

router = APIRouter(tags=["images"])
DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "/api/studies/{study_id}/images",
    response_model=ImageRead,
    status_code=status.HTTP_201_CREATED,
)
def upload_image(
    study_id: int,
    db: DbSession,
    file: Annotated[UploadFile, File(description="Imagen PNG o JPEG")],
    angle: Annotated[Angle, Form()],
    modality: Annotated[Modality, Form()],
) -> Image:
    if db.get(Study, study_id) is None:
        raise HTTPException(status_code=404, detail="Estudio no encontrado")

    try:
        storage_key = storage.save(file)
    except storage.ImageTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except storage.InvalidImageError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    image = Image(
        study_id=study_id,
        angle=int(angle),
        modality=modality.value,
        storage_key=storage_key,
    )
    db.add(image)
    try:
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(storage_key)
        raise
    db.refresh(image)
    return image


@router.get("/api/images/{image_id}")
def get_image(image_id: int, db: DbSession) -> FileResponse:
    image = db.get(Image, image_id)
    if image is None:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    try:
        with storage.open(image.storage_key) as stored:
            path = stored.name
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Archivo de imagen no encontrado") from exc
    media_type = "image/png" if image.storage_key.endswith(".png") else "image/jpeg"
    return FileResponse(path, media_type=media_type, headers={"Cache-Control": "no-store"})
