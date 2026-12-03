"""Unit tests for the pure rule engine (README cases T01-T06)."""

import pytest

from app.services.evaluation import (
    RULE_VERSION,
    build_snapshot,
    clinically_equal,
    compression_pct,
    evaluate,
)


def m(diameter=None, velocity=None, quality="adequate", patency=None, notes=None):
    return {
        "diameter_mm": diameter,
        "velocity_cm_s": velocity,
        "patency": patency,
        "quality": quality,
        "notes": notes,
    }


def snap(m0=None, m90=None, m180=None):
    return {"0": m0, "90": m90, "180": m180}


def test_rule_version():
    assert RULE_VERSION == "1.0"
    assert evaluate(snap()).rule_version == "1.0"


def test_t01_full_compression_meets_criteria():
    result = evaluate(snap(m(7.4, 30), m180=m(0, 0, patency="occluded")))
    assert result.compression_pct == pytest.approx(100.0)
    assert result.status == "criteria_met"
    assert result.criteria_met is True
    assert result.diameter_criterion == result.velocity_criterion == "met"


def test_t02_half_compression_does_not_meet_criteria():
    result = evaluate(snap(m(8, 30), m180=m(4, 35, patency="patent")))
    assert result.compression_pct == pytest.approx(50.0)
    assert result.status == "criteria_not_met"
    assert result.criteria_met is False
    assert result.diameter_criterion == result.velocity_criterion == "not_met"


def test_t03_discordant_findings_not_met_with_review_reason():
    result = evaluate(snap(m(7, 30), m180=m(3, 0)))
    assert result.status == "criteria_not_met"
    assert result.diameter_criterion == "not_met"
    assert result.velocity_criterion == "met"
    assert any("revisar" in reason for reason in result.reasons)


def test_t04_unmeasured_flow_is_not_evaluable_and_not_zero():
    result = evaluate(snap(m(7, 30), m180=m(0, None)))
    assert result.status == "not_evaluable"
    assert result.velocity_criterion == "not_evaluable"
    assert result.diameter_criterion == "met"
    assert result.criteria_met is False


@pytest.mark.parametrize("quality", ["limited", "inadequate", None])
def test_t05_insufficient_quality_is_not_evaluable(quality):
    result = evaluate(snap(m(7, 30), m180=m(0, 0, quality=quality)))
    assert result.status == "not_evaluable"
    assert result.compression_pct is None
    assert any("revisión técnica" in reason for reason in result.reasons)


@pytest.mark.parametrize("baseline", [m(0, 30), m(None, 30), None, m(7, 30, quality="limited")])
def test_t06_baseline_zero_or_unknown_has_no_percentage(baseline):
    result = evaluate(snap(baseline, m180=m(0, 0)))
    assert result.compression_pct is None
    assert result.status == "not_evaluable"


def test_missing_180_is_not_evaluable():
    result = evaluate(snap(m(7, 30)))
    assert result.status == "not_evaluable"
    assert "No hay medición a 180°." in result.reasons


def test_unmeasured_180_diameter_is_not_evaluable():
    result = evaluate(snap(m(7, 30), m180=m(None, 0)))
    assert result.status == "not_evaluable"
    assert result.compression_pct is None


@pytest.mark.parametrize("m180", [
    m(2, 0, patency="occluded"),
    m(0, 0, patency="patent"),
    m(0, 0, patency="not_assessable"),
])
def test_contradictory_or_unassessable_patency_is_not_evaluable(m180):
    assert evaluate(snap(m(7, 30), m180=m180)).status == "not_evaluable"


def test_no_tolerance_near_zero_is_not_occlusion():
    result = evaluate(snap(m(7, 30), m180=m(0.01, 0.01)))
    assert result.status == "criteria_not_met"
    assert result.diameter_criterion == result.velocity_criterion == "not_met"


def test_compression_requires_adequate_quality():
    assert compression_pct(snap(m(8), m180=m(4, quality="limited"))) is None
    assert compression_pct(snap(m(8), m180=m(4))) == pytest.approx(50.0)


def test_build_snapshot_and_clinical_equality():
    class Row:
        def __init__(self, angle, **values):
            self.angle = angle
            self.__dict__.update(m(**values))

    snapshot = build_snapshot([Row(0, diameter=7), Row(180, diameter=0, velocity=0)])
    assert snapshot["90"] is None
    assert snapshot["0"]["diameter_mm"] == 7
    assert snapshot["180"]["velocity_cm_s"] == 0

    with_notes = build_snapshot([Row(0, diameter=7, notes="x"), Row(180, diameter=0, velocity=0)])
    assert clinically_equal(snapshot, with_notes)
    changed = build_snapshot([Row(0, diameter=7.1), Row(180, diameter=0, velocity=0)])
    assert not clinically_equal(snapshot, changed)
