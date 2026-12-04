import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import {
  CRITERION_LABELS, NOT_A_DIAGNOSIS, PATENCY_LABELS, QUALITY_LABELS, REVIEW_LABELS,
  STATUS_LABELS, formatPct, formatValue, listEvaluations,
} from '../services/evaluations'
import { imageUrl } from '../services/images'
import { getStudy } from '../services/studies'
import type { Angle, Evaluation, MeasurementValues, Study } from '../types/studies'

const ANGLES: Angle[] = [0, 90, 180]

export function StudyReportPage() {
  const { id } = useParams()
  const [study, setStudy] = useState<Study | null>(null)
  const [evaluations, setEvaluations] = useState<Evaluation[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    const numericId = Number(id)
    if (!Number.isInteger(numericId) || numericId < 1) return
    const controller = new AbortController()
    Promise.all([getStudy(numericId, controller.signal), listEvaluations(numericId, controller.signal)])
      .then(([loadedStudy, history]) => { setStudy(loadedStudy); setEvaluations(history) })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : 'No se pudo cargar el reporte.')
      })
    return () => controller.abort()
  }, [id])

  const latest = evaluations[0] ?? null
  function measurement(angle: Angle): MeasurementValues | null {
    if (latest) return latest.measurements_snapshot[String(angle)] ?? null
    return study?.measurements.find((item) => item.angle === angle) ?? null
  }

  if (error) return <p role="alert" className="text-red-700">{error}</p>
  if (!study) return <p>Cargando reporte…</p>

  return <article className="report-page mx-auto max-w-4xl rounded border bg-white p-6 text-slate-900 print:border-0 print:p-0">
    <div className="print-hide mb-5 flex items-center justify-between gap-3">
      <Link to={`/studies/${study.id}`} className="text-blue-700 hover:underline">← Volver al estudio</Link>
      <button type="button" onClick={() => window.print()} className="rounded bg-blue-700 px-4 py-2 text-white">Imprimir</button>
    </div>
    <header className="report-header border-b pb-4">
      <h1 className="text-2xl font-semibold">Reporte de investigación</h1>
      <p className="mt-2 text-sm">Código anónimo: <strong>{study.subject_code}</strong> · Lateralidad: {study.laterality === 'left' ? 'Izquierda' : 'Derecha'}</p>
      <p className="text-sm">Estudio creado: {new Date(study.created_at).toLocaleString('es-MX')}</p>
      {latest && <p className="text-sm">Evaluación: {new Date(latest.created_at).toLocaleString('es-MX')} · Regla v{latest.rule_version}</p>}
    </header>

    {(latest?.review_status === 'outdated' || latest?.review_status === 'pending') &&
      <p className="my-4 rounded border-2 border-amber-600 bg-amber-50 p-3 font-semibold text-amber-950">
        {latest.review_status === 'outdated' ? 'Evaluación desactualizada: las mediciones cambiaron.' : 'Evaluación pendiente de revisión del especialista.'}
      </p>}
    <p className="my-4 rounded border border-blue-300 bg-blue-50 p-3 text-sm font-medium">{NOT_A_DIAGNOSIS}</p>

    <section className="report-section mt-5">
      <h2 className="text-lg font-semibold">Mediciones por posición</h2>
      <p className="text-xs text-slate-600">{latest ? 'Valores de la instantánea usada en la evaluación.' : 'Valores vigentes; aún no hay evaluación.'}</p>
      <table className="mt-2 w-full border-collapse text-left text-sm">
        <thead><tr className="bg-slate-100"><th className="border p-2">Posición</th><th className="border p-2">Diámetro</th><th className="border p-2">Velocidad</th><th className="border p-2">Permeabilidad</th><th className="border p-2">Calidad técnica</th><th className="border p-2">Notas</th></tr></thead>
        <tbody>{ANGLES.map((angle) => {
          const m = measurement(angle)
          return <tr key={angle}><td className="border p-2">{angle}°</td><td className="border p-2">{formatValue(m?.diameter_mm, 'mm')}</td><td className="border p-2">{formatValue(m?.velocity_cm_s, 'cm/s')}</td><td className="border p-2">{m?.patency ? PATENCY_LABELS[m.patency] : '—'}</td><td className="border p-2">{m?.quality ? QUALITY_LABELS[m.quality] : '—'}</td><td className="border p-2">{m?.notes ?? '—'}</td></tr>
        })}</tbody>
      </table>
    </section>

    <section className="report-section mt-5">
      <h2 className="text-lg font-semibold">Evaluación y revisión</h2>
      {latest ? <div className="mt-2 grid gap-1 text-sm sm:grid-cols-2">
        <p>Compresión: <strong>{formatPct(latest.compression_pct)}</strong></p>
        <p>Estado: <strong>{STATUS_LABELS[latest.status]}</strong></p>
        <p>Criterio de diámetro: {latest.diameter_criterion ? CRITERION_LABELS[latest.diameter_criterion] : 'No evaluable'}</p>
        <p>Criterio de flujo: {latest.velocity_criterion ? CRITERION_LABELS[latest.velocity_criterion] : 'No evaluable'}</p>
        <p>Revisión: {REVIEW_LABELS[latest.review_status]}</p>
        <p>Versión de reglas: {latest.rule_version}</p>
        <p className="sm:col-span-2">Observaciones: {latest.review_notes ?? '—'}</p>
        {latest.reasons.length > 0 && <div className="sm:col-span-2"><p>Motivos:</p><ul className="list-inside list-disc">{latest.reasons.map((reason, index) => <li key={index}>{reason}</li>)}</ul></div>}
      </div> : <p className="mt-2 text-sm">Sin evaluación registrada.</p>}
    </section>

    <section className="report-section mt-5">
      <h2 className="text-lg font-semibold">Imágenes por posición</h2>
      <div className="mt-2 grid grid-cols-3 gap-3">{ANGLES.map((angle) => {
        const image = study.images.find((item) => item.angle === angle)
        return <div key={angle} className="min-w-0 rounded border p-2 text-center text-xs">
          <p className="font-semibold">{angle}°</p>
          {image ? <img src={imageUrl(image.id)} alt={`Ultrasonido a ${angle} grados`} className="mt-1 h-32 w-full object-contain" /> : <p className="mt-4">Sin imagen</p>}
        </div>
      })}</div>
    </section>
    <p className="mt-5 border-t pt-3 text-xs font-semibold">{NOT_A_DIAGNOSIS}</p>
  </article>
}
