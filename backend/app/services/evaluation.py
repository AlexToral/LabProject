"""Deterministic evaluation of the proposed vTOS research criteria (rule_version 1.0).

Pure code: no database or HTTP access. The input is a measurement snapshot keyed by
angle ("0", "90", "180"), exactly as stored in ``Evaluation.measurements_snapshot``,
so any stored evaluation can be reproduced from its snapshot and rule version.

Missing values stay ``None`` and are never treated as 0. No tolerances, alternative
thresholds or rounding are used to declare an occlusion.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

RULE_VERSION = "1.0"

Status = Literal["criteria_met", "criteria_not_met", "not_evaluable"]
Criterion = Literal["met", "not_met", "not_evaluable"]

SNAPSHOT_FIELDS = ("diameter_mm", "velocity_cm_s", "patency", "quality", "notes")


@dataclass(frozen=True)
class EvaluationResult:
    status: Status
    criteria_met: bool
    compression_pct: float | None
    diameter_criterion: Criterion
    velocity_criterion: Criterion
    reasons: list[str] = field(default_factory=list)
    rule_version: str = RULE_VERSION


def _angle(snapshot: Mapping[str, Any], angle: int) -> Mapping[str, Any]:
    value = snapshot.get(str(angle))
    return value if isinstance(value, Mapping) else {}


def _adequate(measurement: Mapping[str, Any]) -> bool:
    return measurement.get("quality") == "adequate"


def compression_pct(snapshot: Mapping[str, Any]) -> float | None:
    """(D0 - D180) / D0 * 100, only with adequate quality at both angles and D0 > 0."""
    m0, m180 = _angle(snapshot, 0), _angle(snapshot, 180)
    d0, d180 = m0.get("diameter_mm"), m180.get("diameter_mm")
    if d0 is None or d180 is None or not (_adequate(m0) and _adequate(m180)) or d0 <= 0:
        return None
    return (d0 - d180) / d0 * 100


def _criterion(value: float | None, adequate: bool) -> Criterion:
    if value is None or not adequate:
        return "not_evaluable"
    return "met" if value == 0 else "not_met"


def evaluate(snapshot: Mapping[str, Any]) -> EvaluationResult:
    m0, m180 = _angle(snapshot, 0), _angle(snapshot, 180)
    d0 = m0.get("diameter_mm")
    d180, v180 = m180.get("diameter_mm"), m180.get("velocity_cm_s")
    adequate_180 = _adequate(m180)
    reasons: list[str] = []

    diameter = _criterion(d180, adequate_180)
    velocity = _criterion(v180, adequate_180)

    # Baseline (0°).
    baseline_ok = True
    if not m0:
        reasons.append("No hay medición basal a 0°.")
        baseline_ok = False
    elif d0 is None:
        reasons.append("Diámetro basal a 0° no medido.")
        baseline_ok = False
    elif d0 == 0:
        reasons.append("Diámetro basal a 0° igual a 0 mm: basal no evaluable.")
        baseline_ok = False
    elif not _adequate(m0):
        reasons.append("Calidad técnica insuficiente a 0°.")
        baseline_ok = False

    # Maneuver (180°).
    if not m180:
        reasons.append("No hay medición a 180°.")
    else:
        if not adequate_180:
            reasons.append(
                "Calidad técnica insuficiente a 180°: la ausencia de señal no equivale "
                "a ausencia de flujo; requiere revisión técnica."
            )
        if d180 is None:
            reasons.append("Diámetro a 180° no medido (no se asume 0).")
        if v180 is None:
            reasons.append("Velocidad a 180° no medida (no se asume 0).")

    # Contradictory findings at 180°.
    contradictory = False
    patency = m180.get("patency")
    if patency == "not_assessable":
        reasons.append("Permeabilidad a 180° no valorable.")
        contradictory = True
    elif patency == "occluded" and ((d180 or 0) > 0 or (v180 or 0) > 0):
        reasons.append("Contradicción: vena marcada como ocluida con diámetro o flujo > 0 a 180°.")
        contradictory = True
    elif patency == "patent" and d180 == 0 and v180 == 0:
        reasons.append("Contradicción: vena marcada como permeable con diámetro y flujo 0 a 180°.")
        contradictory = True

    pct = compression_pct(snapshot)

    if not baseline_ok or contradictory or "not_evaluable" in (diameter, velocity):
        status: Status = "not_evaluable"
    elif diameter == "met" and velocity == "met":
        status = "criteria_met"
        reasons.append("Diámetro y velocidad a 180° iguales a 0 con adquisición adecuada.")
    else:
        status = "criteria_not_met"
        if diameter != velocity:
            reasons.append(
                "Hallazgos discordantes: solo uno de los dos criterios se cumple; "
                "revisar hallazgos."
            )
        else:
            reasons.append("Ninguno de los dos criterios se cumple.")

    return EvaluationResult(
        status=status,
        criteria_met=status == "criteria_met",
        compression_pct=pct,
        diameter_criterion=diameter,
        velocity_criterion=velocity,
        reasons=reasons,
    )


CLINICAL_FIELDS = ("diameter_mm", "velocity_cm_s", "patency", "quality")
ANGLE_KEYS = ("0", "90", "180")


def build_snapshot(measurements: Any) -> dict[str, dict[str, Any] | None]:
    """Exact copy of the current measurements, keyed by angle; missing angles are None."""
    snapshot: dict[str, dict[str, Any] | None] = dict.fromkeys(ANGLE_KEYS)
    for item in measurements:
        snapshot[str(item.angle)] = {name: getattr(item, name) for name in SNAPSHOT_FIELDS}
    return snapshot


def clinically_equal(first: Mapping[str, Any], second: Mapping[str, Any]) -> bool:
    """True when two snapshots share every value the rules depend on (notes excluded)."""
    for key in ANGLE_KEYS:
        a, b = _angle(first, int(key)), _angle(second, int(key))
        if any(a.get(name) != b.get(name) for name in CLINICAL_FIELDS):
            return False
    return True
