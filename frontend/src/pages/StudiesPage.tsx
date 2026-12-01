import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { deleteStudy, listStudies } from '../services/studies'
import type { Study } from '../types/studies'

const PAGE_SIZE = 20

export function StudiesPage() {
  const [page, setPage] = useState(0)
  const [studies, setStudies] = useState<Study[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [deleting, setDeleting] = useState<Study | null>(null)
  const [busy, setBusy] = useState(false)
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    listStudies(PAGE_SIZE, page * PAGE_SIZE, controller.signal)
      .then(setStudies)
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : 'No se pudieron cargar los estudios.')
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [page, revision])

  function goToPage(next: number) {
    setLoading(true)
    setError('')
    setPage(next)
  }

  async function confirmDelete() {
    if (!deleting) return
    setBusy(true)
    setError('')
    try {
      await deleteStudy(deleting.id)
      setDeleting(null)
      if (studies.length === 1 && page > 0) goToPage(page - 1)
      else {
        setLoading(true)
        setRevision((value) => value + 1)
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'No se pudo eliminar el estudio.')
    } finally {
      setBusy(false)
    }
  }

  return <section>
    <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-2xl font-semibold">Estudios</h1>
      <Link to="/studies/new" className="rounded bg-blue-700 px-4 py-2 text-sm font-medium text-white">Nuevo estudio</Link>
    </div>
    {error && <p role="alert" className="mb-4 rounded border border-red-300 bg-red-50 p-3 text-red-800">{error}</p>}
    {loading ? <p>Cargando estudios…</p> : studies.length === 0 ? (
      <p className="rounded border bg-white p-6 text-slate-600">{page === 0 ? 'Todavía no hay estudios.' : 'No hay más estudios.'}</p>
    ) : <div className="overflow-x-auto rounded border bg-white">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-100"><tr>
          <th className="px-4 py-3">Código anónimo</th><th className="px-4 py-3">Lateralidad</th>
          <th className="px-4 py-3">Creado</th><th className="px-4 py-3">Última evaluación</th><th className="px-4 py-3">Acciones</th>
        </tr></thead>
        <tbody>{studies.map((study) => <tr key={study.id} className="border-t">
          <td className="px-4 py-3"><Link className="text-blue-700 hover:underline" to={`/studies/${study.id}`}>{study.subject_code}</Link></td>
          <td className="px-4 py-3">{study.laterality === 'left' ? 'Izquierda' : 'Derecha'}</td>
          <td className="px-4 py-3">{new Date(study.created_at).toLocaleString('es-MX')}</td>
          <td className="px-4 py-3">{study.latest_evaluation_status ?? 'Sin evaluación'}</td>
          <td className="px-4 py-3"><button type="button" onClick={() => setDeleting(study)} className="text-red-700 hover:underline">Eliminar</button></td>
        </tr>)}</tbody>
      </table>
    </div>}
    <div className="mt-4 flex items-center gap-3 text-sm">
      <button type="button" disabled={page === 0 || loading} onClick={() => goToPage(page - 1)} className="rounded border px-3 py-2 disabled:opacity-50">Anterior</button>
      <span>Página {page + 1}</span>
      <button type="button" disabled={studies.length < PAGE_SIZE || loading} onClick={() => goToPage(page + 1)} className="rounded border px-3 py-2 disabled:opacity-50">Siguiente</button>
    </div>
    {deleting && <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4">
      <div role="dialog" aria-modal="true" aria-labelledby="delete-title" className="w-full max-w-md rounded bg-white p-6 shadow-xl">
        <h2 id="delete-title" className="text-lg font-semibold">Eliminar estudio</h2>
        <p className="mt-2 text-sm">Se eliminará {deleting.subject_code} y sus imágenes. Esta acción no se puede deshacer.</p>
        <div className="mt-5 flex justify-end gap-3">
          <button type="button" disabled={busy} onClick={() => setDeleting(null)} className="rounded border px-4 py-2">Cancelar</button>
          <button type="button" disabled={busy} onClick={confirmDelete} className="rounded bg-red-700 px-4 py-2 text-white disabled:opacity-50">{busy ? 'Eliminando…' : 'Eliminar'}</button>
        </div>
      </div>
    </div>}
  </section>
}
