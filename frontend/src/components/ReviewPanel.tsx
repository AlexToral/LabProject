import { useState } from 'react'

import { REVIEW_LABELS, REVIEW_STYLES, reviewEvaluation } from '../services/evaluations'
import type { Evaluation, ReviewStatus } from '../types/studies'

export function ReviewBadge({ status }: { status: ReviewStatus }) {
  return <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium ${REVIEW_STYLES[status]}`}>{REVIEW_LABELS[status]}</span>
}

interface Props {
  evaluation: Evaluation
  onReviewed: (evaluation: Evaluation) => void
  onReevaluate: () => void
  onCorrectMeasurements: () => void
}

export function ReviewPanel({ evaluation, onReviewed, onReevaluate, onCorrectMeasurements }: Props) {
  const [notes, setNotes] = useState(evaluation.review_notes ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const outdated = evaluation.review_status === 'outdated'

  async function submit(status: 'confirmed' | 'corrected') {
    const trimmed = notes.trim()
    if (status === 'corrected' && !trimmed) {
      setError('Escribe las observaciones de la corrección.')
      return
    }
    setBusy(true)
    setError('')
    try {
      onReviewed(await reviewEvaluation(evaluation.id, status, trimmed || null))
      if (status === 'corrected') onCorrectMeasurements()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'No se pudo registrar la revisión.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <aside className="rounded border border-slate-200 p-4" aria-label="Revisión del especialista">
      <div className="flex items-center justify-between gap-2">
        <h4 className="font-semibold">Revisión</h4>
        <ReviewBadge status={evaluation.review_status} />
      </div>
      {evaluation.reviewed_at && <p className="mt-1 text-xs text-slate-500">Revisada: {new Date(evaluation.reviewed_at).toLocaleString('es-MX')}</p>}
      {outdated ? (
        <div className="mt-3 space-y-3">
          <p className="text-sm text-red-800">Las mediciones cambiaron después de esta evaluación. No puede revisarse: genera una nueva.</p>
          <button type="button" onClick={onReevaluate} className="w-full rounded bg-blue-700 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-800">Volver a evaluar</button>
        </div>
      ) : (
        <div className="mt-3 space-y-3">
          <label className="block text-sm">Observaciones
            <textarea rows={3} maxLength={2000} value={notes} onChange={(e) => { setNotes(e.target.value); setError('') }} className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" placeholder="Obligatorias al corregir" />
          </label>
          {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
          <div className="flex flex-wrap gap-2">
            <button type="button" disabled={busy} onClick={() => submit('confirmed')} className="rounded bg-green-700 px-3 py-1.5 text-sm font-medium text-white hover:bg-green-800 disabled:opacity-50">Confirmar</button>
            <button type="button" disabled={busy} onClick={() => submit('corrected')} className="rounded border border-slate-400 px-3 py-1.5 text-sm font-medium hover:bg-slate-100 disabled:opacity-50">Corregir mediciones</button>
          </div>
        </div>
      )}
    </aside>
  )
}
