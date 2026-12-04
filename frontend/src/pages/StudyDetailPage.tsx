import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { ComparisonView } from '../components/ComparisonView'
import { ImageGallery } from '../components/ImageGallery'
import { ImageUploader } from '../components/ImageUploader'
import { MeasurementForm } from '../components/MeasurementForm'
import { ReviewBadge } from '../components/ReviewPanel'
import { STATUS_LABELS, createEvaluation, formatPct, listEvaluations } from '../services/evaluations'
import { getStudy } from '../services/studies'
import type { Evaluation, Measurement, Study, StudyImage } from '../types/studies'

export function StudyDetailPage() {
  const { id } = useParams()
  const [study, setStudy] = useState<Study | null>(null)
  const [evaluations, setEvaluations] = useState<Evaluation[]>([])
  const [error, setError] = useState('')
  const [evaluating, setEvaluating] = useState(false)
  const [evaluateError, setEvaluateError] = useState('')
  const measurementsRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const controller = new AbortController()
    const numericId = Number(id)
    if (!Number.isInteger(numericId) || numericId < 1) return
    Promise.all([getStudy(numericId, controller.signal), listEvaluations(numericId, controller.signal)])
      .then(([loadedStudy, loadedEvaluations]) => {
        setStudy(loadedStudy)
        setEvaluations(loadedEvaluations)
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : 'No se pudo cargar el estudio.')
      })
    return () => controller.abort()
  }, [id])

  function addImage(image: StudyImage) {
    setStudy((current) => current && { ...current, images: [...current.images, image] })
  }

  function saveMeasurement(measurement: Measurement) {
    setStudy((current) => current && {
      ...current,
      measurements: [...current.measurements.filter((item) => item.angle !== measurement.angle), measurement],
    })
    // Saving may have marked evaluations as outdated on the server.
    if (study) listEvaluations(study.id).then(setEvaluations).catch(() => undefined)
  }

  async function evaluate() {
    if (!study) return
    setEvaluating(true)
    setEvaluateError('')
    try {
      const created = await createEvaluation(study.id)
      setEvaluations((current) => [created, ...current])
    } catch (cause) {
      setEvaluateError(cause instanceof Error ? cause.message : 'No se pudo evaluar.')
    } finally {
      setEvaluating(false)
    }
  }

  function replaceEvaluation(updated: Evaluation) {
    setEvaluations((current) => current.map((item) => (item.id === updated.id ? updated : item)))
  }

  const latest = evaluations[0] ?? null

  return (
    <section>
      <Link to="/" className="text-sm text-blue-700 hover:underline">← Volver a estudios</Link>
      <h1 className="mt-4 text-2xl font-semibold">Estudio {study?.subject_code ?? id}</h1>
      {study && <Link to={`/studies/${study.id}/report`} className="mt-2 inline-block text-sm text-blue-700 hover:underline">Ver reporte imprimible</Link>}
      {error ? <p role="alert" className="mt-3 text-red-700">{error}</p> : study ? (
        <div className="mt-4 space-y-8">
          <div className="rounded border bg-white p-5">
            <p>Lateralidad: {study.laterality === 'left' ? 'Izquierda' : 'Derecha'}</p>
            <p className="mt-1">Creado: {new Date(study.created_at).toLocaleString('es-MX')}</p>
            <p className="mt-1">Imágenes: {study.images.length}</p>
          </div>

          <div>
            <h2 className="mb-3 text-lg font-semibold">Comparación 0° / 90° / 180°</h2>
            <ComparisonView
              images={study.images}
              measurements={study.measurements}
              latest={latest}
              evaluating={evaluating}
              evaluateError={evaluateError}
              onEvaluate={evaluate}
              onReviewed={replaceEvaluation}
              onCorrectMeasurements={() => measurementsRef.current?.scrollIntoView({ behavior: 'smooth' })}
            />
          </div>

          <div ref={measurementsRef} className="scroll-mt-4">
            <h2 className="mb-3 text-lg font-semibold">Mediciones por posición</h2>
            <MeasurementForm
              studyId={study.id}
              measurements={study.measurements}
              hasActiveEvaluation={latest !== null && latest.review_status !== 'outdated'}
              onSaved={saveMeasurement}
            />
          </div>

          <div>
            <h2 className="mb-3 text-lg font-semibold">Imágenes</h2>
            <ImageUploader studyId={study.id} onUploaded={addImage} />
            <div className="mt-4"><ImageGallery images={study.images} /></div>
          </div>

          {evaluations.length > 0 && (
            <div>
              <h2 className="mb-3 text-lg font-semibold">Historial de evaluaciones</h2>
              <ol className="divide-y rounded border bg-white">
                {evaluations.map((item) => (
                  <li key={item.id} className="px-4 py-3 text-sm">
                    <details>
                      <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2">
                        <span>{new Date(item.created_at).toLocaleString('es-MX')} · v{item.rule_version}</span>
                        <span>{STATUS_LABELS[item.status]} · {formatPct(item.compression_pct)}</span>
                        <ReviewBadge status={item.review_status} />
                      </summary>
                      <div className="mt-3 border-t pt-3">
                        <p className="font-medium">Instantánea de mediciones de esta evaluación</p>
                        <div className="mt-2 overflow-x-auto"><table className="w-full text-left text-xs">
                          <thead><tr><th>Ángulo</th><th>Diámetro</th><th>Velocidad</th><th>Permeabilidad</th><th>Calidad</th></tr></thead>
                          <tbody>{([0, 90, 180] as const).map((angle) => {
                            const m = item.measurements_snapshot[String(angle)]
                            return <tr key={angle} className="border-t"><td>{angle}°</td><td>{m?.diameter_mm ?? '—'}</td><td>{m?.velocity_cm_s ?? '—'}</td><td>{m?.patency ?? '—'}</td><td>{m?.quality ?? '—'}</td></tr>
                          })}</tbody>
                        </table></div>
                        {item.review_notes && <p className="mt-2">Observaciones: {item.review_notes}</p>}
                      </div>
                    </details>
                  </li>
                ))}
              </ol>
            </div>
          )}
        </div>
      ) : <p className="mt-3">Cargando estudio…</p>}
    </section>
  )
}
