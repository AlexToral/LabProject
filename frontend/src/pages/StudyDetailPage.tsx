import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { ImageGallery } from '../components/ImageGallery'
import { ImageUploader } from '../components/ImageUploader'
import { getStudy } from '../services/studies'
import type { Study, StudyImage } from '../types/studies'

export function StudyDetailPage() {
  const { id } = useParams()
  const [study, setStudy] = useState<Study | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    const numericId = Number(id)
    if (!Number.isInteger(numericId) || numericId < 1) return
    getStudy(numericId, controller.signal)
      .then(setStudy)
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : 'No se pudo cargar el estudio.')
      })
    return () => controller.abort()
  }, [id])

  function addImage(image: StudyImage) {
    setStudy((current) => current && { ...current, images: [...current.images, image] })
  }

  return (
    <section>
      <Link to="/" className="text-sm text-blue-700 hover:underline">← Volver a estudios</Link>
      <h1 className="mt-4 text-2xl font-semibold">Estudio {study?.subject_code ?? id}</h1>
      {error ? <p role="alert" className="mt-3 text-red-700">{error}</p> : study ? (
        <div className="mt-4 space-y-6">
          <div className="rounded border bg-white p-5">
            <p>Lateralidad: {study.laterality === 'left' ? 'Izquierda' : 'Derecha'}</p>
            <p className="mt-1">Creado: {new Date(study.created_at).toLocaleString('es-MX')}</p>
            <p className="mt-1">Imágenes: {study.images.length}</p>
          </div>
          <ImageUploader studyId={study.id} onUploaded={addImage} />
          <div>
            <h2 className="mb-3 text-lg font-semibold">Imágenes por posición</h2>
            <ImageGallery images={study.images} />
          </div>
        </div>
      ) : <p className="mt-3">Cargando estudio…</p>}
    </section>
  )
}
