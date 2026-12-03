import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { ApiError } from '../services/api'
import { createStudy } from '../services/studies'
import type { Laterality } from '../types/studies'

export function NewStudyPage() {
  const navigate = useNavigate()
  const [code, setCode] = useState('')
  const [laterality, setLaterality] = useState<Laterality>('left')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      const study = await createStudy({ subject_code: code, laterality })
      navigate(`/studies/${study.id}`)
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 409) {
        setError('Ya existe un estudio con ese código y lateralidad.')
      } else if (cause instanceof ApiError && cause.status === 422) {
        setError('El código debe tener de 1 a 32 letras, números o guiones; elige una lateralidad válida.')
      } else {
        setError(cause instanceof Error ? cause.message : 'No se pudo crear el estudio.')
      }
    } finally {
      setBusy(false)
    }
  }

  return <section className="max-w-xl">
    <h1 className="text-2xl font-semibold">Nuevo estudio</h1>
    <form onSubmit={submit} className="mt-5 space-y-5 rounded border border-slate-200 bg-white p-6">
      <div>
        <label htmlFor="subject-code" className="block text-sm font-medium">Código anónimo</label>
        <input id="subject-code" required maxLength={32} pattern="[A-Za-z0-9-]+" value={code} onChange={(event) => setCode(event.target.value)} className="mt-1 w-full rounded border border-slate-300 px-3 py-2" />
        <p className="mt-1 text-sm text-slate-600">No introducir nombres ni números de expediente. Usa de 1 a 32 letras, números o guiones.</p>
      </div>
      <div>
        <label htmlFor="laterality" className="block text-sm font-medium">Lateralidad</label>
        <select id="laterality" value={laterality} onChange={(event) => setLaterality(event.target.value as Laterality)} className="mt-1 w-full rounded border border-slate-300 px-3 py-2">
          <option value="left">Izquierda</option><option value="right">Derecha</option>
        </select>
      </div>
      {error && <p role="alert" className="rounded border border-red-300 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      <div className="flex items-center gap-4">
        <button type="submit" disabled={busy} className="rounded bg-blue-700 px-4 py-2 font-medium text-white disabled:opacity-50">{busy ? 'Guardando…' : 'Crear estudio'}</button>
        <Link to="/" className="text-sm text-slate-700 hover:underline">Cancelar</Link>
      </div>
    </form>
  </section>
}
