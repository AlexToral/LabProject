"""Schemas for evaluations and specialist review."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ReviewStatus = Literal["pending", "confirmed", "corrected", "outdated"]


class EvaluationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    study_id: int
    subject_code: str
    laterality: Literal["left", "right"]
    diameter_0_mm: float | None
    diameter_180_mm: float | None
    velocity_180_cm_s: float | None
    compression_pct: float | None
    criteria_met: bool
    status: Literal["criteria_met", "criteria_not_met", "not_evaluable"]
    diameter_criterion: str | None
    velocity_criterion: str | None
    reasons: list[str]
    rule_version: str
    review_status: ReviewStatus
    review_notes: str | None
    reviewed_at: datetime | None
    review_history: list[dict[str, Any]]
    measurements_snapshot: dict[str, Any]
    created_at: datetime


class ReviewUpdate(BaseModel):
    review_status: Literal["confirmed", "corrected"]
    review_notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def notes_required_when_corrected(self) -> "ReviewUpdate":
        if self.review_status == "corrected" and not (self.review_notes or "").strip():
            raise ValueError("Las observaciones son obligatorias al marcar 'corrected'.")
        return self
