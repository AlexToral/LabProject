# Motor de evaluación — `rule_version` 1.0

Implementación: `backend/app/services/evaluation.py` (función pura `evaluate(snapshot)`,
sin acceso a base de datos ni HTTP). Pruebas: `backend/tests/test_evaluation_rules.py`.

> Resultado de apoyo a la investigación. No constituye un diagnóstico ni sustituye la valoración clínica.

Las decisiones de la versión 1.0 fueron confirmadas por el especialista,
según comunicación del responsable del proyecto del 3 de diciembre de 2026.

## Entrada

Instantánea de mediciones por ángulo (`"0"`, `"90"`, `"180"`), idéntica a
`evaluations.measurements_snapshot`. Por eso cualquier evaluación guardada puede
reproducirse con su instantánea y su `rule_version`.

## Porcentaje de compresión

`compression_pct = (D0 − D180) / D0 × 100`, solo si `D0` y `D180` no son `null`, ambos
tienen `quality = adequate` y `D0 > 0`. En otro caso, `null` («No calculable»).

## Criterios a 180°

| Criterio | `met` | `not_met` | `not_evaluable` |
| --- | --- | --- | --- |
| `diameter_criterion` | `D180 == 0` | `D180 > 0` | `D180` nulo o calidad no adecuada |
| `velocity_criterion` | `V180 == 0` | `V180 > 0` | `V180` nulo o calidad no adecuada |

Sin tolerancias, umbrales alternativos ni redondeos: `0.01` no es `0`.

## Estado

1. **`not_evaluable`** si ocurre cualquiera de:
   - basal no evaluable: sin medición a 0°, `D0` nulo, `D0 = 0` o calidad a 0° no adecuada;
   - algún criterio `not_evaluable` (dato faltante o calidad insuficiente a 180°);
   - permeabilidad a 180° `not_assessable`, o contradictoria (`occluded` con diámetro o flujo > 0; `patent` con diámetro y flujo = 0).
2. **`criteria_met`** si ambos criterios son `met`.
3. **`criteria_not_met`** en otro caso. Si solo uno se cumple, se añade el motivo «Hallazgos discordantes… revisar hallazgos».

Cada evaluación devuelve también `reasons`, una lista de motivos legibles.

## Casos de prueba

| Caso | Entrada | Resultado |
| --- | --- | --- |
| T01 | D0 7.4, D180 0, V180 0, adecuado | 100 %, `criteria_met` |
| T02 | D0 8, D180 4, V180 35 | 50 %, `criteria_not_met` |
| T03 | D180 3, V180 0, adecuado | `criteria_not_met` + motivo de revisión |
| T04 | D180 0, V180 no medido | `not_evaluable` |
| T05 | Calidad a 180° insuficiente | `not_evaluable` (revisión técnica) |
| T06 | D0 = 0 o desconocido | sin porcentaje, `not_evaluable` |
