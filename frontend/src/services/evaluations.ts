import { request } from './studies'
import type {
  Angle,
  Criterion,
  Evaluation,
  EvaluationStatus,
  Measurement,
  MeasurementValues,
  Patency,
  Quality,
  ReviewStatus,
} from '../types/studies'

export const NOT_A_DIAGNOSIS =
  'Resultado de apoyo a la investigación. No constituye un diagnóstico ni sustituye la valoración clínica.'

export const STATUS_LABELS: Record<EvaluationStatus, string> = {
  criteria_met: 'Cumple los criterios propuestos de investigación',
  criteria_not_met: 'No cumple ambos criterios propuestos',
  not_evaluable: 'No evaluable / requiere revisión',
}

export const STATUS_STYLES: Record<EvaluationStatus, string> = {
  criteria_met: 'border-amber-300 bg-amber-50 text-amber-900',
  criteria_not_met: 'border-slate-300 bg-slate-50 text-slate-900',
  not_evaluable: 'border-red-300 bg-red-50 text-red-900',
}

export const REVIEW_LABELS: Record<ReviewStatus, string> = {
  pending: 'Revisión pendiente',
  confirmed: 'Confirmada',
  corrected: 'Corregida',
  outdated: 'Desactualizada',
}

export const REVIEW_STYLES: Record<ReviewStatus, string> = {
  pending: 'bg-slate-200 text-slate-800',
  confirmed: 'bg-green-100 text-green-800',
  corrected: 'bg-blue-100 text-blue-800',
  outdated: 'bg-red-100 text-red-800',
}

export const CRITERION_LABELS: Record<Criterion, string> = {
  met: 'Se cumple',
  not_met: 'No se cumple',
  not_evaluable: 'No evaluable',
}

export const PATENCY_LABELS: Record<Patency, string> = {
  patent: 'Permeable',
  occluded: 'Ocluida',
  not_assessable: 'No valorable',
}

export const QUALITY_LABELS: Record<Quality, string> = {
  adequate: 'Adecuada',
  limited: 'Limitada',
  inadequate: 'Inadecuada',
}

/** Shows a missing value as "—" (never as 0). */
export function formatValue(value: number | null | undefined, unit: string): string {
  return value === null || value === undefined ? '—' : `${value} ${unit}`
}

export function formatPct(value: number | null): string {
  return value === null ? 'No calculable' : `${value.toFixed(1)} %`
}

export function saveMeasurement(studyId: number, angle: Angle, values: MeasurementValues): Promise<Measurement> {
  return request<Measurement>(`/api/studies/${studyId}/measurements/${angle}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(values),
  })
}

export function listEvaluations(studyId: number, signal?: AbortSignal): Promise<Evaluation[]> {
  return request<Evaluation[]>(`/api/studies/${studyId}/evaluations`, { signal })
}

export function createEvaluation(studyId: number): Promise<Evaluation> {
  return request<Evaluation>(`/api/studies/${studyId}/evaluations`, { method: 'POST' })
}

export function reviewEvaluation(
  evaluationId: number,
  review_status: 'confirmed' | 'corrected',
  review_notes: string | null,
): Promise<Evaluation> {
  return request<Evaluation>(`/api/evaluations/${evaluationId}/review`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ review_status, review_notes }),
  })
}
