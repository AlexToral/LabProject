import { useState } from 'react'

import {
  CRITERION_LABELS,
  NOT_A_DIAGNOSIS,
  PATENCY_LABELS,
  QUALITY_LABELS,
  STATUS_LABELS,
  STATUS_STYLES,
  formatPct,
  formatValue,
} from '../services/evaluations'
import { ANGLES, MODALITY_LABELS, imageUrl } from '../services/images'
import type { Angle, Evaluation, Measurement, StudyImage } from '../types/studies'
import { ReviewPanel } from './ReviewPanel'

interface Props {
  images: StudyImage[]
  measurements: Measurement[]
  latest: Evaluation | null
  evaluating: boolean
  evaluateError: string
  onEvaluate: () => void
  onReviewed: (evaluation: Evaluation) => void
  onCorrectMeasurements: () => void
}

export function ComparisonView({ images, measurements, latest, evaluating, evaluateError, onEvaluate, onReviewed, onCorrectMeasurements }: Props) {
  return (
    <div className="space-y-4">
      <div className="grid gap-4 md:grid-cols-3">
        {ANGLES.map((angle) => (
          <AngleColumn
            key={angle}
            angle={angle}
            images={images.filter((image) => image.angle === angle)}
            measurement={measurements.find((item) => item.angle === angle)}
          />
        ))}
      </div>

      <div className="rounded border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-lg font-semibold">Evaluación de criterios</h3>
          <button type="button" onClick={onEvaluate} disabled={evaluating} className="rounded bg-blue-700 px-4 py-2 text-sm font-medium text-white hover:bg-blue-800 disabled:opacity-50">
            {evaluating ? 'Evaluando…' : 'Evaluar criterios'}
          </button>
        </div>
        {evaluateError && <p role="alert" className="mt-2 text-sm text-red-700">{evaluateError}</p>}
        {latest ? (
          <div className="mt-4 grid gap-4 lg:grid-cols-[2fr_1fr]">
            <EvaluationResult evaluation={latest} />
            <ReviewPanel key={`${latest.id}-${latest.review_status}`} evaluation={latest} onReviewed={onReviewed} onReevaluate={onEvaluate} onCorrectMeasurements={onCorrectMeasurements} />
          </div>
        ) : (
          <p className="mt-3 text-sm text-slate-600">Todavía no hay evaluaciones. Registra las mediciones y pulsa «Evaluar criterios».</p>
        )}
        <p className="mt-4 text-xs font-medium text-slate-600">{NOT_A_DIAGNOSIS}</p>
      </div>
    </div>
  )
}

function AngleColumn({ angle, images, measurement }: { angle: Angle; images: StudyImage[]; measurement?: Measurement }) {
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const selected = images.find((image) => image.id === selectedId) ?? images[0]

  return (
    <section className="flex flex-col rounded border border-slate-200 bg-white p-4" aria-label={`Posición ${angle}°`}>
      <h3 className="text-lg font-semibold">{angle}°</h3>
      {selected ? (
        <>
          {images.length > 1 && (
            <label className="mt-2 text-xs text-slate-600">Imagen
              <select value={selected.id} onChange={(e) => setSelectedId(Number(e.target.value))} className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-sm">
                {images.map((image) => <option key={image.id} value={image.id}>{MODALITY_LABELS[image.modality]} · #{image.id}</option>)}
              </select>
            </label>
          )}
          <img src={imageUrl(selected.id)} alt={`${angle}° · ${MODALITY_LABELS[selected.modality]} · #${selected.id}`} className="mt-2 aspect-square w-full rounded bg-slate-900 object-contain" />
        </>
      ) : (
        <div className="mt-2 flex aspect-square w-full items-center justify-center rounded border border-dashed border-slate-300 text-sm text-slate-500">Sin imagen</div>
      )}
      <dl className="mt-3 grid grid-cols-2 gap-x-2 gap-y-1 text-sm">
        <dt className="text-slate-600">Diámetro</dt><dd>{formatValue(measurement?.diameter_mm, 'mm')}</dd>
        <dt className="text-slate-600">Velocidad</dt><dd>{formatValue(measurement?.velocity_cm_s, 'cm/s')}</dd>
        <dt className="text-slate-600">Permeabilidad</dt><dd>{measurement?.patency ? PATENCY_LABELS[measurement.patency] : '—'}</dd>
        <dt className="text-slate-600">Calidad</dt><dd>{measurement?.quality ? QUALITY_LABELS[measurement.quality] : '—'}</dd>
      </dl>
      {measurement?.notes && <p className="mt-2 text-xs text-slate-600">{measurement.notes}</p>}
    </section>
  )
}

export function EvaluationResult({ evaluation }: { evaluation: Evaluation }) {
  return (
    <div className={`rounded border p-4 ${STATUS_STYLES[evaluation.status]}`}>
      <p className="text-xs uppercase tracking-wide opacity-80">Resultado (rule_version {evaluation.rule_version})</p>
      <p className="mt-1 text-lg font-semibold">{STATUS_LABELS[evaluation.status]}</p>
      <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
        <dt>Compresión 0° → 180°</dt><dd className="font-medium">{formatPct(evaluation.compression_pct)}</dd>
        <dt>Criterio diámetro 180° = 0</dt><dd>{evaluation.diameter_criterion ? CRITERION_LABELS[evaluation.diameter_criterion] : '—'}</dd>
        <dt>Criterio velocidad 180° = 0</dt><dd>{evaluation.velocity_criterion ? CRITERION_LABELS[evaluation.velocity_criterion] : '—'}</dd>
        <dt>Generada</dt><dd>{new Date(evaluation.created_at).toLocaleString('es-MX')}</dd>
      </dl>
      {evaluation.reasons.length > 0 && (
        <ul className="mt-3 list-disc space-y-1 pl-5 text-sm">
          {evaluation.reasons.map((reason) => <li key={reason}>{reason}</li>)}
        </ul>
      )}
    </div>
  )
}
