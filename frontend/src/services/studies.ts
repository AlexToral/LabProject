import { API_URL, ApiError } from './api'
import type { Study, StudyCreate } from '../types/studies'

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { Accept: 'application/json', ...init.headers },
  })
  if (!response.ok) {
    const payload: unknown = await response.json().catch(() => null)
    const detail =
      payload && typeof payload === 'object' && 'detail' in payload
        ? payload.detail
        : null
    const message = typeof detail === 'string'
      ? detail
      : response.status === 422
        ? (init.method === 'POST' && path === '/api/studies' ? 'Revisa el código y la lateralidad.' : 'Revisa los datos enviados.')
        : `La solicitud falló (${response.status}).`
    throw new ApiError(response.status, message)
  }
  return response.status === 204 ? (undefined as T) : ((await response.json()) as T)
}

export interface StudyFilters {
  laterality?: string
  evaluation_status?: string
  review_status?: string
  subject_code?: string
}

export function listStudies(limit = 20, offset = 0, signal?: AbortSignal, filters: StudyFilters = {}): Promise<Study[]> {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) })
  for (const [key, value] of Object.entries(filters)) {
    if (value) params.set(key, value)
  }
  return request<Study[]>(`/api/studies?${params.toString()}`, { signal })
}

export function getStudy(id: number, signal?: AbortSignal): Promise<Study> {
  return request<Study>(`/api/studies/${id}`, { signal })
}

export function createStudy(payload: StudyCreate): Promise<Study> {
  return request<Study>('/api/studies', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function deleteStudy(id: number): Promise<void> {
  return request<void>(`/api/studies/${id}`, { method: 'DELETE' })
}
