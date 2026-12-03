import { useState } from 'react'
import type { FormEvent } from 'react'

import { PATENCY_LABELS, QUALITY_LABELS, saveMeasurement } from '../services/evaluations'
import { ANGLES } from '../services/images'
import type { Angle, Measurement, MeasurementValues, Patency, Quality } from '../types/studies'

interface Draft {
  diameter: string
  velocity: string
  patency: Patency | ''
  quality: Quality | ''
  notes: string
}

function toDraft(measurement?: Measurement): Draft {
  return {
    diameter: measurement?.diameter_mm?.toString() ?? '',
    velocity: measurement?.velocity_cm_s?.toString() ?? '',
    patency: measurement?.patency ?? '',
    quality: measurement?.quality ?? '',
    notes: measurement?.notes ?? '',
  }
}

/** Empty input means "not measured" (null) — never 0. Returns an error string if invalid. */
function parseNumber(raw: string, label: string): number | null | string {
  const text = raw.trim().replace(',', '.')
  if (text === '') return null
  const value = Number(text)
  if (!Number.isFinite(value)) return `${label}: introduce un número.`
  if (value < 0) return `${label}: no puede ser negativo.`
  return value
}

function toValues(draft: Draft): MeasurementValues | string {
  const diameter = parseNumber(draft.diameter, 'Diámetro')
  if (typeof diameter === 'string') return diameter
  const velocity = parseNumber(draft.velocity, 'Velocidad')
  if (typeof velocity === 'string') return velocity
  return {
    diameter_mm: diameter,
    velocity_cm_s: velocity,
    patency: draft.patency || null,
    quality: draft.quality || null,
    notes: draft.notes.trim() || null,
  }
}

interface Props {
  studyId: number
  measurements: Measurement[]
  hasActiveEvaluation: boolean
  onSaved: (measurement: Measurement) => void
}

export function MeasurementForm({ studyId, measurements, hasActiveEvaluation, onSaved }: Props) {
  return (
    <div className="space-y-3">
      {hasActiveEvaluation && (
        <p className="rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
          Existe una evaluación vigente. Si cambias diámetro, velocidad, permeabilidad o calidad, quedará
          desactualizada y será necesario volver a evaluar.
        </p>
      )}
      <p className="text-sm text-slate-600">Deja un campo vacío si no se midió: se guarda como «no medido» (—), nunca como 0.</p>
      {ANGLES.map((angle) => (
        <MeasurementRow
          key={angle}
          studyId={studyId}
          angle={angle}
          measurement={measurements.find((item) => item.angle === angle)}
          onSaved={onSaved}
        />
      ))}
    </div>
  )
}

const inputClass = 'mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm'

function MeasurementRow({ studyId, angle, measurement, onSaved }: {
  studyId: number
  angle: Angle
  measurement?: Measurement
  onSaved: (measurement: Measurement) => void
}) {
  const [draft, setDraft] = useState<Draft>(() => toDraft(measurement))
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)

  function update<K extends keyof Draft>(key: K, value: Draft[K]) {
    setDraft((current) => ({ ...current, [key]: value }))
    setMessage(null)
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    const values = toValues(draft)
    if (typeof values === 'string') {
      setMessage({ ok: false, text: values })
      return
    }
    setSaving(true)
    try {
      const saved = await saveMeasurement(studyId, angle, values)
      setDraft(toDraft(saved))
      onSaved(saved)
      setMessage({ ok: true, text: 'Medición guardada.' })
    } catch (cause) {
      setMessage({ ok: false, text: cause instanceof Error ? cause.message : 'No se pudo guardar.' })
    } finally {
      setSaving(false)
    }
  }

  const id = (name: string) => `m-${angle}-${name}`

  return (
    <form onSubmit={submit} className="rounded border border-slate-200 bg-white p-4" aria-label={`Medición a ${angle}°`}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-semibold">{angle}°</h3>
        {measurement && <span className="text-xs text-slate-500">Actualizada: {new Date(measurement.updated_at).toLocaleString('es-MX')}</span>}
      </div>
      <div className="mt-2 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <label htmlFor={id('d')} className="text-sm">Diámetro (mm)
          <input id={id('d')} inputMode="decimal" placeholder="—" value={draft.diameter} onChange={(e) => update('diameter', e.target.value)} className={inputClass} />
        </label>
        <label htmlFor={id('v')} className="text-sm">Velocidad (cm/s)
          <input id={id('v')} inputMode="decimal" placeholder="—" value={draft.velocity} onChange={(e) => update('velocity', e.target.value)} className={inputClass} />
        </label>
        <label htmlFor={id('p')} className="text-sm">Permeabilidad
          <select id={id('p')} value={draft.patency} onChange={(e) => update('patency', e.target.value as Patency | '')} className={inputClass}>
            <option value="">— Sin registrar</option>
            {(Object.keys(PATENCY_LABELS) as Patency[]).map((key) => <option key={key} value={key}>{PATENCY_LABELS[key]}</option>)}
          </select>
        </label>
        <label htmlFor={id('q')} className="text-sm">Calidad técnica
          <select id={id('q')} value={draft.quality} onChange={(e) => update('quality', e.target.value as Quality | '')} className={inputClass}>
            <option value="">— Sin registrar</option>
            {(Object.keys(QUALITY_LABELS) as Quality[]).map((key) => <option key={key} value={key}>{QUALITY_LABELS[key]}</option>)}
          </select>
        </label>
      </div>
      <label htmlFor={id('n')} className="mt-3 block text-sm">Notas
        <textarea id={id('n')} rows={2} maxLength={2000} value={draft.notes} onChange={(e) => update('notes', e.target.value)} className={inputClass} />
      </label>
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <button type="submit" disabled={saving} className="rounded bg-blue-700 px-4 py-1.5 text-sm font-medium text-white hover:bg-blue-800 disabled:opacity-50">
          {saving ? 'Guardando…' : `Guardar ${angle}°`}
        </button>
        {message && <p role={message.ok ? 'status' : 'alert'} className={`text-sm ${message.ok ? 'text-green-700' : 'text-red-700'}`}>{message.text}</p>}
      </div>
    </form>
  )
}
