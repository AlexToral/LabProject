import { useEffect, useState } from 'react'

import { ANGLES, MODALITY_LABELS, imageUrl } from '../services/images'
import type { Modality, StudyImage } from '../types/studies'

const MIN_ZOOM = 1
const MAX_ZOOM = 4
const ZOOM_STEP = 0.5

function describe(image: StudyImage): string {
  return `${image.angle}° · ${MODALITY_LABELS[image.modality]} · #${image.id}`
}

export function ImageGallery({ images }: { images: StudyImage[] }) {
  const [selected, setSelected] = useState<StudyImage | null>(null)

  if (images.length === 0) {
    return <p className="rounded border bg-white p-5 text-slate-600">Este estudio todavía no tiene imágenes.</p>
  }

  const modalities = Object.keys(MODALITY_LABELS) as Modality[]

  return (
    <div className="space-y-6">
      {ANGLES.map((angle) => {
        const byAngle = images.filter((image) => image.angle === angle)
        return (
          <section key={angle} className="rounded border border-slate-200 bg-white p-5">
            <h3 className="text-lg font-semibold">{angle}° <span className="text-sm font-normal text-slate-500">({byAngle.length} {byAngle.length === 1 ? 'imagen' : 'imágenes'})</span></h3>
            {byAngle.length === 0 ? <p className="mt-2 text-sm text-slate-500">Sin imágenes en esta posición.</p> : (
              modalities.map((modality) => {
                const group = byAngle.filter((image) => image.modality === modality)
                if (group.length === 0) return null
                return (
                  <div key={modality} className="mt-4">
                    <h4 className="text-sm font-medium text-slate-700">{MODALITY_LABELS[modality]}</h4>
                    <ul className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
                      {group.map((image) => (
                        <li key={image.id}>
                          <button type="button" onClick={() => setSelected(image)} className="block w-full overflow-hidden rounded border bg-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-600" aria-label={`Ampliar imagen ${describe(image)}`}>
                            <img src={imageUrl(image.id)} alt={describe(image)} loading="lazy" className="aspect-square w-full object-contain" />
                          </button>
                        </li>
                      ))}
                    </ul>
                  </div>
                )
              })
            )}
          </section>
        )
      })}
      {selected && <ImageViewer image={selected} onClose={() => setSelected(null)} />}
    </div>
  )
}

function ImageViewer({ image, onClose }: { image: StudyImage; onClose: () => void }) {
  const [zoom, setZoom] = useState(MIN_ZOOM)
  const zoomIn = () => setZoom((value) => Math.min(MAX_ZOOM, value + ZOOM_STEP))
  const zoomOut = () => setZoom((value) => Math.max(MIN_ZOOM, value - ZOOM_STEP))

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
      else if (event.key === '+' || event.key === '=') zoomIn()
      else if (event.key === '-') zoomOut()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-slate-950/90" role="dialog" aria-modal="true" aria-label={`Imagen ${describe(image)}`}>
      <div className="flex flex-wrap items-center justify-between gap-3 p-3 text-white">
        <p className="text-sm">{describe(image)}</p>
        <div className="flex items-center gap-2">
          <button type="button" onClick={zoomOut} disabled={zoom <= MIN_ZOOM} className="rounded border border-white/40 px-3 py-1 disabled:opacity-40" aria-label="Alejar">−</button>
          <span className="w-14 text-center text-sm">{Math.round(zoom * 100)}%</span>
          <button type="button" onClick={zoomIn} disabled={zoom >= MAX_ZOOM} className="rounded border border-white/40 px-3 py-1 disabled:opacity-40" aria-label="Acercar">+</button>
          <button type="button" onClick={() => setZoom(MIN_ZOOM)} className="rounded border border-white/40 px-3 py-1 text-sm">Restablecer</button>
          <button type="button" onClick={onClose} autoFocus className="rounded bg-white px-3 py-1 text-sm font-medium text-slate-900">Cerrar</button>
        </div>
      </div>
      <div className="flex-1 overflow-auto" onClick={(event) => { if (event.target === event.currentTarget) onClose() }}>
        <img
          src={imageUrl(image.id)}
          alt={describe(image)}
          onClick={zoom === MIN_ZOOM ? zoomIn : undefined}
          className={`mx-auto max-w-none ${zoom === MIN_ZOOM ? 'cursor-zoom-in' : ''}`}
          style={zoom === MIN_ZOOM
            ? { maxWidth: '100%', maxHeight: '100%', margin: 'auto' }
            : { width: `${zoom * 100}%`, maxWidth: 'none' }}
        />
      </div>
    </div>
  )
}
