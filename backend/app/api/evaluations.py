"""Generate, list and review rule-based evaluations."""

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Evaluation, Measurement, Study
from app.schemas.evaluations import EvaluationRead, ReviewUpdate
from app.services.evaluation import build_snapshot, evaluate

router = APIRouter(tags=["evaluations"])
DbSession = Annotated[Session, Depends(get_db)]


def _value(snapshot: dict[str, Any], angle: str, name: str) -> float | None:
    measurement = snapshot.get(angle)
    return measurement.get(name) if isinstance(measurement, dict) else None


def _to_read(evaluation: Evaluation, study: Study) -> EvaluationRead:
    snapshot = evaluation.measurements_snapshot or {}
    return EvaluationRead(
        id=evaluation.id,
        study_id=study.id,
        subject_code=study.subject_code,
        laterality=study.laterality,
        diameter_0_mm=_value(snapshot, "0", "diameter_mm"),
        diameter_180_mm=_value(snapshot, "180", "diameter_mm"),
        velocity_180_cm_s=_value(snapshot, "180", "velocity_cm_s"),
        compression_pct=evaluation.compression_pct,
        criteria_met=evaluation.criteria_met,
        status=evaluation.status,
        diameter_criterion=evaluation.diameter_criterion,
        velocity_criterion=evaluation.velocity_criterion,
        reasons=evaluation.reasons or [],
        rule_version=evaluation.rule_version,
        review_status=evaluation.review_status,
        review_notes=evaluation.review_notes,
        reviewed_at=evaluation.reviewed_at,
        review_history=evaluation.review_history or [],
        measurements_snapshot=snapshot,
        created_at=evaluation.created_at,
    )


def _get_study(db: Session, study_id: int) -> Study:
    study = db.get(Study, study_id)
    if study is None:
        raise HTTPException(status_code=404, detail="Estudio no encontrado")
    return study


@router.post(
    "/api/studies/{study_id}/evaluations",
    response_model=EvaluationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_evaluation(study_id: int, db: DbSession) -> EvaluationRead:
    study = _get_study(db, study_id)
    snapshot = build_snapshot(
        db.scalars(select(Measurement).where(Measurement.study_id == study_id))
    )
    result = evaluate(snapshot)
    evaluation = Evaluation(
        study_id=study_id,
        compression_pct=result.compression_pct,
        criteria_met=result.criteria_met,
        status=result.status,
        diameter_criterion=result.diameter_criterion,
        velocity_criterion=result.velocity_criterion,
        reasons=result.reasons,
        rule_version=result.rule_version,
        review_status="pending",
        measurements_snapshot=snapshot,
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    return _to_read(evaluation, study)


@router.get("/api/studies/{study_id}/evaluations", response_model=list[EvaluationRead])
def list_evaluations(study_id: int, db: DbSession) -> list[EvaluationRead]:
    study = _get_study(db, study_id)
    evaluations = db.scalars(
        select(Evaluation)
        .where(Evaluation.study_id == study_id)
        .order_by(Evaluation.created_at.desc(), Evaluation.id.desc())
    )
    return [_to_read(evaluation, study) for evaluation in evaluations]


@router.patch("/api/evaluations/{evaluation_id}/review", response_model=EvaluationRead)
def review_evaluation(evaluation_id: int, payload: ReviewUpdate, db: DbSession) -> EvaluationRead:
    evaluation = db.get(Evaluation, evaluation_id)
    if evaluation is None:
        raise HTTPException(status_code=404, detail="Evaluación no encontrada")
    if evaluation.review_status == "outdated":
        raise HTTPException(
            status_code=409,
            detail="La evaluación está desactualizada: genera una nueva evaluación.",
        )
    evaluation.review_status = payload.review_status
    evaluation.review_notes = (payload.review_notes or "").strip() or None
    evaluation.reviewed_at = datetime.now(UTC)
    evaluation.review_history = [
        *(evaluation.review_history or []),
        {
            "status": evaluation.review_status,
            "notes": evaluation.review_notes,
            "at": evaluation.reviewed_at.isoformat(),
        },
    ]
    db.commit()
    db.refresh(evaluation)
    return _to_read(evaluation, evaluation.study)
