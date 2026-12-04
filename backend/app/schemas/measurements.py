"""Schemas for per-angle measurements."""

from typing import Literal

from pydantic import BaseModel, Field

Patency = Literal["patent", "occluded", "not_assessable"]
Quality = Literal["adequate", "limited", "inadequate"]


class MeasurementUpsert(BaseModel):
    """Empty values are ``null`` ("not measured") and are never converted to 0."""

    diameter_mm: float | None = Field(default=None, ge=0, description="Diámetro en mm")
    velocity_cm_s: float | None = Field(
        default=None, ge=0, description="Magnitud de la velocidad en cm/s"
    )
    patency: Patency | None = None
    quality: Quality | None = None
    notes: str | None = Field(default=None, max_length=2000)
