"""Create or update the current measurement of a study for one angle."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Evaluation, Measurement, Study
from app.schemas.images import Angle
from app.schemas.measurements import MeasurementUpsert
from app.schemas.studies import MeasurementRead
from app.services.evaluation import build_snapshot, clinically_equal

router = APIRouter(tags=["measurements"])
DbSession = Annotated[Session, Depends(get_db)]


@router.put("/api/studies/{study_id}/measurements/{angle}", response_model=MeasurementRead)
def upsert_measurement(
    study_id: int, angle: Angle, payload: MeasurementUpsert, db: DbSession
) -> Measurement:
    study = db.get(Study, study_id)
    if study is None:
        raise HTTPException(status_code=404, detail="Estudio no encontrado")

    measurement = db.scalar(
        select(Measurement).where(
            Measurement.study_id == study_id, Measurement.angle == int(angle)
        )
    )
    if measurement is None:
        measurement = Measurement(study_id=study_id, angle=int(angle))
        db.add(measurement)
    for name, value in payload.model_dump().items():
        setattr(measurement, name, value)
    measurement.updated_at = func.now()
    db.flush()

    # E4-01: evaluations whose snapshot no longer matches become outdated (never deleted).
    current = build_snapshot(
        db.scalars(select(Measurement).where(Measurement.study_id == study_id))
    )
    evaluations = db.scalars(
        select(Evaluation).where(
            Evaluation.study_id == study_id, Evaluation.review_status != "outdated"
        )
    )
    for evaluation in evaluations:
        if not clinically_equal(evaluation.measurements_snapshot, current):
            evaluation.review_status = "outdated"
            evaluation.review_history = [
                *(evaluation.review_history or []),
                {"status": "outdated", "notes": None, "at": datetime.now(UTC).isoformat()},
            ]

    db.commit()
    db.refresh(measurement)
    return measurement
