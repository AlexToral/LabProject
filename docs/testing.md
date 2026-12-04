# Verificación del MVP

Esta matriz vincula los casos T01–T09 del README con pruebas ejecutables. Las imágenes usadas en las pruebas son sintéticas; no contienen datos de pacientes. Estas pruebas verifican el software y no constituyen validación clínica.

| Caso | Prueba automatizada | Comportamiento comprobado |
| --- | --- | --- |
| T01 | `backend/tests/test_evaluation_rules.py::test_t01_full_compression_meets_criteria` | Compresión completa y criterios cumplidos. |
| T02 | `backend/tests/test_evaluation_rules.py::test_t02_half_compression_does_not_meet_criteria` | Compresión parcial; no cumple ambos criterios. |
| T03 | `backend/tests/test_evaluation_rules.py::test_t03_discordant_findings_not_met_with_review_reason` | Hallazgos discordantes y motivo de revisión. |
| T04 | `backend/tests/test_evaluation_rules.py::test_t04_unmeasured_flow_is_not_evaluable_and_not_zero` | Flujo ausente no se interpreta como cero. |
| T05 | `backend/tests/test_evaluation_rules.py::test_t05_insufficient_quality_is_not_evaluable` | Calidad insuficiente impide evaluar. |
| T06 | `backend/tests/test_evaluation_rules.py::test_t06_baseline_zero_or_unknown_has_no_percentage` | Basal cero o desconocido no produce porcentaje. |
| T07 | `backend/tests/test_images.py` y `backend/tests/test_evaluations_api.py::test_t07_invalid_measurement_rejected` | Archivo, ángulo, modalidad y medición inválidos se rechazan. |
| T08 | `backend/tests/test_evaluations_api.py::test_t08_modified_measurement_outdates_reviewed_evaluation` | Editar una medición conserva el historial y desactualiza la revisión. |
| T09 | `backend/tests/test_evaluations_api.py::test_t09_bilateral_studies_are_evaluated_independently` | Laterales del mismo sujeto se evalúan por separado. |

## Flujo completo

`backend/tests/test_mvp_flow.py::test_create_upload_measure_evaluate_review_and_retrieve` recorre la API desde la creación del estudio hasta la recuperación de imágenes, mediciones y evaluación revisada. Luego modifica una medición y comprueba que la evaluación anterior permanezca en el historial y aparezca desactualizada.

## Persistencia con Docker Compose

Se comprobó con un proyecto Compose aislado y datos sintéticos: se levantaron `db`, `backend` y `frontend`; se creó un estudio, se subió un PNG, se evaluó y revisó; se ejecutó `docker compose down` sin `-v`; al levantar de nuevo los servicios, el estudio, la evaluación confirmada y el PNG seguían accesibles mediante la API. Los volúmenes `pgdata` y `uploads` conservaron los datos durante el reinicio.

Para repetirlo en un entorno propio, configurar `.env` según el README y ejecutar `docker compose up -d --build`, realizar el flujo en la aplicación, `docker compose down`, `docker compose up -d` y volver a consultar el estudio y sus imágenes. No usar `down -v` si se desea conservar la información.

## Interfaz y reporte

La lista permite filtrar por código anónimo, lateralidad, resultado de la evaluación más reciente y estado de revisión. El detalle muestra el historial con la instantánea de mediciones de cada evaluación. El reporte imprimible presenta mediciones, criterios, estado de revisión e imágenes; indica expresamente que la evaluación automatizada no es un diagnóstico definitivo y destaca las evaluaciones pendientes o desactualizadas.

Con el estudio sintético, se revisó el reporte cargado en Chrome headless y se generó un PDF A4 de una página. La revisión de impresión en otros navegadores y con estudios reales autorizados queda pendiente antes de usar el reporte fuera del entorno de desarrollo.
