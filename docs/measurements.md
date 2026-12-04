# Mediciones por ángulo

`PUT /api/studies/{id}/measurements/{angle}` crea o actualiza la medición vigente de
un estudio para el ángulo `0`, `90` o `180` (cualquier otro ángulo → 422). Existe una
sola medición vigente por estudio y ángulo.

| Campo | Tipo | Regla |
| --- | --- | --- |
| `diameter_mm` | número o `null` | ≥ 0. `null` = no medido. |
| `velocity_cm_s` | número o `null` | Magnitud ≥ 0. `null` = no medido. |
| `patency` | `patent`, `occluded`, `not_assessable` o `null` | Permeabilidad observada. |
| `quality` | `adequate`, `limited`, `inadequate` o `null` | Calidad técnica de la adquisición. |
| `notes` | texto o `null` | Máximo 2000 caracteres. |

- Un valor faltante **nunca** se convierte en `0`: `null` y `0` se distinguen en la API y en la base de datos.
- Solo `quality = adequate` permite evaluar criterios; `limited`, `inadequate` o `null` producen «No evaluable».
- Al guardar, las evaluaciones del estudio cuya instantánea difiere en diámetro, velocidad, permeabilidad o calidad pasan a `review_status = outdated` (no se borran). Cambiar solo `notes` no invalida la revisión.

Los valores de `patency` y `quality` fueron confirmados por el especialista,
según comunicación del responsable del proyecto del 3 de diciembre de 2026.
Cada cambio de revisión se agrega a `review_history`; las revisiones anteriores
permanecen disponibles aunque cambien las mediciones.
