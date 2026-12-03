"""Request and response schemas for anonymized studies."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.images import Modality


class StudyCreate(BaseModel):
    subject_code: str = Field(
        min_length=1,
        max_length=32,
        pattern=r"^[A-Za-z0-9-]+$",
        description="Código anónimo: 1 a 32 caracteres ASCII, letras, números o guiones.",
    )
    laterality: Literal["left", "right"]


class ImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    study_id: int
    angle: int
    modality: Modality
    created_at: datetime


class MeasurementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    angle: int
    diameter_mm: float | None
    velocity_cm_s: float | None
    patency: str | None
    quality: str | None
    notes: str | None
    updated_at: datetime


class StudyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_code: str
    laterality: Literal["left", "right"]
    created_at: datetime
    latest_evaluation_status: str | None
    images: list[ImageRead]
    measurements: list[MeasurementRead]
