import { API_URL, ApiError } from './api'
import type { Angle, Modality, StudyImage } from '../types/studies'

const DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024
const configuredMax = Number(import.meta.env.VITE_MAX_UPLOAD_BYTES)

/** Must match the backend MAX_UPLOAD_BYTES; the backend remains the final check. */
export const MAX_UPLOAD_BYTES =
  Number.isInteger(configuredMax) && configuredMax > 0 ? configuredMax : DEFAULT_MAX_UPLOAD_BYTES

export const ANGLES: readonly Angle[] = [0, 90, 180]

export const MODALITY_LABELS: Record<Modality, string> = {
  b_mode: 'Modo B',
  color_doppler: 'Doppler color',
  spectral_doppler: 'Doppler espectral',
}

const PNG_SIGNATURE = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]
const JPEG_SIGNATURE = [0xff, 0xd8, 0xff]

function startsWith(bytes: Uint8Array, signature: number[]): boolean {
  return signature.every((value, index) => bytes[index] === value)
}

export function formatBytes(bytes: number): string {
  return bytes >= 1024 * 1024
    ? `${(bytes / (1024 * 1024)).toFixed(1)} MB`
    : `${Math.ceil(bytes / 1024)} KB`
}

/**
 * Rejects files before upload: checks size and the real type via magic bytes
 * (not only the extension or the browser-reported MIME type).
 * Returns an error message, or null when the file looks valid.
 */
export async function validateImageFile(file: File): Promise<string | null> {
  if (file.size === 0) return 'El archivo está vacío.'
  if (file.size > MAX_UPLOAD_BYTES) {
    return `El archivo pesa ${formatBytes(file.size)}; el máximo es ${formatBytes(MAX_UPLOAD_BYTES)}.`
  }
  const header = new Uint8Array(await file.slice(0, PNG_SIGNATURE.length).arrayBuffer())
  if (!startsWith(header, PNG_SIGNATURE) && !startsWith(header, JPEG_SIGNATURE)) {
    return 'Solo se aceptan imágenes PNG o JPEG.'
  }
  return null
}

export function imageUrl(id: number): string {
  return `${API_URL}/api/images/${id}`
}

function errorMessage(status: number, body: string): string {
  try {
    const payload: unknown = JSON.parse(body)
    if (payload && typeof payload === 'object' && 'detail' in payload) {
      const { detail } = payload
      if (typeof detail === 'string') return detail
      if (Array.isArray(detail)) return 'El ángulo, la modalidad o el archivo no son válidos.'
    }
  } catch {
    // Non-JSON error body: fall through to the generic message.
  }
  if (status === 413) return 'El archivo excede el tamaño máximo permitido.'
  return `La carga falló (${status}).`
}

export interface UploadParams {
  studyId: number
  file: File
  angle: Angle
  modality: Modality
  onProgress?: (fraction: number) => void
  signal?: AbortSignal
}

/** Uses XMLHttpRequest because fetch does not report upload progress. */
export function uploadImage({ studyId, file, angle, modality, onProgress, signal }: UploadParams): Promise<StudyImage> {
  return new Promise((resolve, reject) => {
    const form = new FormData()
    form.append('file', file)
    form.append('angle', String(angle))
    form.append('modality', modality)

    const xhr = new XMLHttpRequest()
    xhr.open('POST', `${API_URL}/api/studies/${studyId}/images`)
    xhr.setRequestHeader('Accept', 'application/json')
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress?.(event.loaded / event.total)
    }
    xhr.onload = () => {
      if (xhr.status === 201) {
        resolve(JSON.parse(xhr.responseText) as StudyImage)
      } else {
        reject(new ApiError(xhr.status, errorMessage(xhr.status, xhr.responseText)))
      }
    }
    xhr.onerror = () => reject(new ApiError(0, 'No se pudo conectar con el servidor.'))
    xhr.onabort = () => reject(new DOMException('Carga cancelada', 'AbortError'))
    signal?.addEventListener('abort', () => xhr.abort(), { once: true })
    xhr.send(form)
  })
}
