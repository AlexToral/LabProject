import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react'

import {
  ANGLES,
  MAX_UPLOAD_BYTES,
  MODALITY_LABELS,
  formatBytes,
  uploadImage,
  validateImageFile,
} from '../services/images'
import type { Angle, Modality, StudyImage } from '../types/studies'

interface Props {
  studyId: number
  onUploaded: (image: StudyImage) => void
}

export function ImageUploader({ studyId, onUploaded }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const controllerRef = useRef<AbortController | null>(null)
  const [file, setFile] = useState<File | null>(null)
  const [angle, setAngle] = useState<Angle>(0)
  const [modality, setModality] = useState<Modality>('b_mode')
  const [progress, setProgress] = useState<number | null>(null)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => () => controllerRef.current?.abort(), [])

  async function selectFile(event: ChangeEvent<HTMLInputElement>) {
    setError('')
    setSuccess('')
    const selected = event.target.files?.[0] ?? null
    if (!selected) {
      setFile(null)
      return
    }
    const problem = await validateImageFile(selected)
    if (problem) {
      setFile(null)
      setError(problem)
      event.target.value = ''
      return
    }
    setFile(selected)
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file) return
    setError('')
    setSuccess('')
    setProgress(0)
    const controller = new AbortController()
    controllerRef.current = controller
    try {
      const image = await uploadImage({
        studyId, file, angle, modality, signal: controller.signal, onProgress: setProgress,
      })
      onUploaded(image)
      setSuccess(`Imagen cargada en ${angle}° · ${MODALITY_LABELS[modality]}.`)
      setFile(null)
      if (inputRef.current) inputRef.current.value = ''
    } catch (cause) {
      if (!controller.signal.aborted) {
        setError(cause instanceof Error ? cause.message : 'No se pudo cargar la imagen.')
      }
    } finally {
      controllerRef.current = null
      setProgress(null)
    }
  }

  const uploading = progress !== null

  return (
    <form onSubmit={submit} className="space-y-4 rounded border border-slate-200 bg-white p-5">
      <h2 className="text-lg font-semibold">Cargar imagen</h2>
      <p className="rounded border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
        Verificar que la imagen no contenga datos identificativos incrustados.
      </p>
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="sm:col-span-3">
          <label htmlFor="image-file" className="block text-sm font-medium">Archivo (PNG o JPEG, máx. {formatBytes(MAX_UPLOAD_BYTES)})</label>
          <input
            ref={inputRef}
            id="image-file"
            type="file"
            accept="image/png,image/jpeg"
            disabled={uploading}
            onChange={selectFile}
            className="mt-1 block w-full text-sm file:mr-3 file:rounded file:border-0 file:bg-slate-100 file:px-3 file:py-2"
          />
        </div>
        <div>
          <label htmlFor="image-angle" className="block text-sm font-medium">Ángulo</label>
          <select id="image-angle" value={angle} disabled={uploading} onChange={(event) => setAngle(Number(event.target.value) as Angle)} className="mt-1 w-full rounded border border-slate-300 px-3 py-2">
            {ANGLES.map((value) => <option key={value} value={value}>{value}°</option>)}
          </select>
        </div>
        <div className="sm:col-span-2">
          <label htmlFor="image-modality" className="block text-sm font-medium">Modalidad</label>
          <select id="image-modality" value={modality} disabled={uploading} onChange={(event) => setModality(event.target.value as Modality)} className="mt-1 w-full rounded border border-slate-300 px-3 py-2">
            {(Object.keys(MODALITY_LABELS) as Modality[]).map((value) => <option key={value} value={value}>{MODALITY_LABELS[value]}</option>)}
          </select>
        </div>
      </div>
      {uploading && (
        <div>
          <div className="h-2 w-full overflow-hidden rounded bg-slate-200" role="progressbar" aria-label="Progreso de la carga" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(progress * 100)}>
            <div className="h-full bg-blue-700 transition-[width]" style={{ width: `${Math.round(progress * 100)}%` }} />
          </div>
          <p className="mt-1 text-sm text-slate-600">Cargando… {Math.round(progress * 100)}%</p>
        </div>
      )}
      {error && <p role="alert" className="rounded border border-red-300 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {success && <p role="status" className="rounded border border-green-300 bg-green-50 p-3 text-sm text-green-800">{success}</p>}
      <div className="flex items-center gap-3">
        <button type="submit" disabled={!file || uploading} className="rounded bg-blue-700 px-4 py-2 font-medium text-white disabled:opacity-50">
          {uploading ? 'Cargando…' : 'Cargar imagen'}
        </button>
        {uploading && (
          <button type="button" onClick={() => controllerRef.current?.abort()} className="rounded border px-4 py-2 text-sm">Cancelar</button>
        )}
      </div>
    </form>
  )
}
