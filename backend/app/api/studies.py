"""CRUD for anonymized studies."""

from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.database import get_db
from app.models import Evaluation, Study
from app.schemas.studies import StudyCreate, StudyRead

router = APIRouter(prefix="/api/studies", tags=["studies"])
DbSession = Annotated[Session, Depends(get_db)]


def _with_children():
    return (
        selectinload(Study.images),
        selectinload(Study.measurements),
        selectinload(Study.evaluations),
    )


def _get_study(db: Session, study_id: int) -> Study:
    study = db.scalar(
        select(Study).where(Study.id == study_id).options(*_with_children())
    )
    if study is None:
        raise HTTPException(status_code=404, detail="Estudio no encontrado")
    return study


def _image_path(storage_key: str, upload_dir: Path) -> Path:
    """Resolve a stored image key without allowing paths outside UPLOAD_DIR."""
    target = (upload_dir / storage_key).resolve()
    if target == upload_dir or not target.is_relative_to(upload_dir):
        raise HTTPException(status_code=500, detail="Ruta de imagen almacenada no válida")
    return target


@router.post("", response_model=StudyRead, status_code=status.HTTP_201_CREATED)
def create_study(payload: StudyCreate, db: DbSession) -> Study:
    study = Study(**payload.model_dump())
    db.add(study)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Ya existe un estudio de este sujeto para esa lateralidad",
        ) from exc
    return _get_study(db, study.id)


@router.get("", response_model=list[StudyRead])
def list_studies(
    db: DbSession,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    laterality: Literal["left", "right"] | None = None,
    evaluation_status: Literal["criteria_met", "criteria_not_met", "not_evaluable", "none"] | None = None,
    review_status: Literal["pending", "confirmed", "corrected", "outdated"] | None = None,
    subject_code: str | None = Query(default=None, max_length=32),
) -> list[Study]:
    if evaluation_status == "none" and review_status is not None:
        return []
    latest_evaluation_id = (
        select(Evaluation.id)
        .where(Evaluation.study_id == Study.id)
        .order_by(Evaluation.created_at.desc(), Evaluation.id.desc())
        .limit(1)
        .correlate(Study)
        .scalar_subquery()
    )
    statement = (
        select(Study)
        .options(*_with_children())
        .order_by(Study.created_at.desc(), Study.id.desc())
        .limit(limit)
        .offset(offset)
    )
    if laterality is not None:
        statement = statement.where(Study.laterality == laterality)
    if subject_code:
        statement = statement.where(
            func.lower(Study.subject_code).contains(subject_code.lower(), autoescape=True)
        )
    if evaluation_status == "none":
        statement = statement.where(latest_evaluation_id.is_(None))
    elif evaluation_status is not None or review_status is not None:
        statement = statement.join(Evaluation, Evaluation.id == latest_evaluation_id)
        if evaluation_status is not None:
            statement = statement.where(Evaluation.status == evaluation_status)
    if review_status is not None:
        statement = statement.where(Evaluation.review_status == review_status)
    return list(db.scalars(statement))


@router.get("/{study_id}", response_model=StudyRead)
def get_study(study_id: int, db: DbSession) -> Study:
    return _get_study(db, study_id)


@router.delete("/{study_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_study(study_id: int, db: DbSession) -> None:
    study = _get_study(db, study_id)
    upload_dir = Path(get_settings().upload_dir).resolve()
    paths = [_image_path(image.storage_key, upload_dir) for image in study.images]

    try:
        db.delete(study)
        db.flush()
        for path in paths:
            path.unlink(missing_ok=True)
        db.commit()
    except OSError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="No se pudo eliminar una imagen") from exc
    except Exception:
        db.rollback()
        raise
