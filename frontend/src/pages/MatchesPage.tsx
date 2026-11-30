import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertCircle, CheckCircle2, Clock, RefreshCw, X, Info } from 'lucide-react'
import { getApiError } from '../lib/api'
import { services } from '../lib/services'
import type { Match } from '../types'

function Badge({ children, tone = 'muted' }: { children: React.ReactNode; tone?: 'muted' | 'green' | 'amber' | 'red' }) {
  const tones = { muted: 'bg-slate-100 text-slate-700', green: 'bg-emerald-50 text-emerald-700', amber: 'bg-amber-50 text-amber-800', red: 'bg-red-50 text-red-700' }
  return <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>
}

// status tone helper reserved for future use if needed

export function MatchesPage() {
  const qc = useQueryClient()
  const [activeRunId, setActiveRunId] = useState<number | null>(null)
  const [selected, setSelected] = useState<Match | null>(null)

  const matches = useQuery({ queryKey: ['matches'], queryFn: services.matches.list })
  const runStatus = useQuery({
    queryKey: ['match-run', activeRunId],
    queryFn: () => services.matches.getRun(activeRunId!),
    enabled: !!activeRunId,
    refetchInterval: (q) => {
      const s = q.state.data?.status
      return s === 'queued' || s === 'running' ? 2000 : false
    },
  })

  useEffect(() => {
    const s = runStatus.data?.status
    if (s === 'completed') { qc.invalidateQueries({ queryKey: ['matches'] }) }
  }, [runStatus.data?.status, qc])

  const accept = useMutation({
    mutationFn: (id: number) => services.matches.accept(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['matches'] }); setSelected(null) },
  })
  const run = useMutation({
    mutationFn: () => services.matches.run({}),
    onSuccess: (data) => { setActiveRunId(data.id) },
  })

  const status = runStatus.data?.status
  const running = run.isPending || status === 'queued' || status === 'running'

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Coincidencias</h1>
          <p className="text-sm text-[var(--muted)]">Transporte compatible para tus rutas y necesidades. Costes, emisiones y desvíos son orientativos.</p>
        </div>
        <button onClick={() => run.mutate()} disabled={running} className="inline-flex items-center gap-2 rounded-xl bg-[var(--primary)] px-4 py-2.5 text-sm font-medium text-white hover:bg-[var(--primary-dark)] disabled:opacity-60">
          <RefreshCw className={`h-4 w-4 ${running ? 'animate-spin' : ''}`} />
          {running ? 'Buscando...' : 'Buscar coincidencias'}
        </button>
      </div>

      {run.error && <div className="flex items-center gap-2 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(run.error)}</div>}
      {activeRunId && status && (
        <div className={`flex items-center gap-2 rounded-xl px-3 py-2 text-sm ${status === 'completed' ? 'bg-emerald-50 text-emerald-800' : status === 'failed' ? 'bg-red-50 text-red-700' : 'bg-amber-50 text-amber-800'}`}>
          {status === 'completed' ? <CheckCircle2 className="h-4 w-4" /> : status === 'failed' ? <AlertCircle className="h-4 w-4" /> : <Clock className="h-4 w-4" />}
          <span>Estado de búsqueda #{activeRunId}: <strong>{status === 'queued' ? 'en cola' : status === 'running' ? 'en proceso' : status === 'completed' ? 'completada' : 'fallida'}</strong></span>
          {runStatus.data?.error && <span className="ml-1">— {runStatus.data.error}</span>}
        </div>
      )}
      {accept.error && <div className="flex items-center gap-2 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(accept.error)}</div>}

      <div className="overflow-auto rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
        {matches.isLoading && <p className="text-sm text-[var(--muted)]">Cargando coincidencias...</p>}
        {matches.error && <div className="flex items-center gap-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(matches.error)}</div>}
        {!matches.isLoading && !matches.error && !(matches.data?.length) && (
          <div className="py-8 text-center">
            <p className="text-sm text-[var(--muted)]">No hay coincidencias todavía.</p>
            <p className="mt-1 text-xs text-[var(--muted)]">Publica capacidad o una necesidad, o pulsa “Buscar coincidencias”.</p>
          </div>
        )}
        {!!matches.data?.length && (
          <table className="w-full text-sm">
            <thead className="text-left text-[var(--muted)]">
              <tr><th className="py-2">Ruta</th><th>Compat.</th><th>Desvío</th><th>CO₂ evitado</th><th>Ahorro</th><th>Estado</th><th></th></tr>
            </thead>
            <tbody>
              {matches.data.map((m: Match) => (
                <tr key={m.id} className="border-t border-[var(--border)] hover:bg-[var(--surface-soft)] cursor-pointer" onClick={() => setSelected(m)}>
                  <td className="py-3 font-medium">Oferta #{m.oferta_id} → Demanda #{m.demanda_id}</td>
                  <td><Badge tone={Number(m.score) >= 70 ? 'green' : Number(m.score) >= 40 ? 'amber' : 'muted'}>{m.score?.toFixed(0) ?? '—'}</Badge></td>
                  <td>{m.ahorro_estimado} km <span className="text-xs text-[var(--muted)]">est.</span></td>
                  <td>{m.co2_evitado_kg} kg <span className="text-xs text-[var(--muted)]">est.</span></td>
                  <td>{m.ahorro_eur != null ? `${m.ahorro_eur} €` : '—'} <span className="text-xs text-[var(--muted)]">est.</span></td>
                  <td><Badge tone={m.estado === 'aceptado' ? 'green' : 'muted'}>{m.estado}</Badge></td>
                  <td className="text-right"><button onClick={(e) => { e.stopPropagation(); setSelected(m) }} className="text-xs text-[var(--primary)] hover:underline">Ver</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {selected && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/30 p-0 md:p-4" onClick={() => setSelected(null)}>
          <div className="h-full w-full max-w-lg overflow-y-auto bg-white p-6 shadow-xl md:rounded-2xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold">Detalle de coincidencia #{selected.id}</h2>
                <p className="text-sm text-[var(--muted)]">Oferta #{selected.oferta_id} · Demanda #{selected.demanda_id}</p>
              </div>
              <button onClick={() => setSelected(null)} className="rounded-lg p-2 hover:bg-[var(--surface-soft)]"><X className="h-4 w-4" /></button>
            </div>
            <div className="mt-5 grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-xl bg-[var(--surface-soft)] p-3"><div className="text-[var(--muted)]">Compatibilidad</div><div className="mt-1 text-lg font-semibold">{selected.score?.toFixed(0) ?? '—'}</div></div>
              <div className="rounded-xl bg-[var(--surface-soft)] p-3"><div className="text-[var(--muted)]">Estado</div><div className="mt-1 font-medium capitalize">{selected.estado}</div></div>
              <div className="rounded-xl bg-[var(--surface-soft)] p-3"><div className="text-[var(--muted)]">Desvío estimado</div><div className="mt-1 font-medium">{selected.ahorro_estimado} km</div></div>
              <div className="rounded-xl bg-[var(--surface-soft)] p-3"><div className="text-[var(--muted)]">CO₂ evitado est.</div><div className="mt-1 font-medium">{selected.co2_evitado_kg} kg</div></div>
              <div className="rounded-xl bg-[var(--surface-soft)] p-3"><div className="text-[var(--muted)]">Coste transporte est.</div><div className="mt-1 font-medium">{selected.coste_enruta_eur != null ? `${selected.coste_enruta_eur} €` : '—'}</div></div>
              <div className="rounded-xl bg-[var(--surface-soft)] p-3"><div className="text-[var(--muted)]">Coste tradicional est.</div><div className="mt-1 font-medium">{selected.coste_tradicional_eur != null ? `${selected.coste_tradicional_eur} €` : '—'}</div></div>
              <div className="rounded-xl bg-[var(--surface-soft)] p-3"><div className="text-[var(--muted)]">Ahorro potencial</div><div className="mt-1 font-medium text-[var(--primary-dark)]">{selected.ahorro_eur != null ? `${selected.ahorro_eur} €` : '—'}</div></div>
              <div className="rounded-xl bg-[var(--surface-soft)] p-3"><div className="text-[var(--muted)]">Ingreso transportista est.</div><div className="mt-1 font-medium">{selected.ingreso_transportista_eur != null ? `${selected.ingreso_transportista_eur} €` : '—'}</div></div>
            </div>
            <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
              <div className="flex items-center gap-1 font-medium"><Info className="h-3.5 w-3.5" /> Estimación orientativa</div>
              <p className="mt-1">Valores calculados por el motor con datos disponibles. No son precios finales ni emisiones medidas. Procedencia: {selected.procedencia || 'estimada'}.</p>
            </div>
            <div className="mt-5 flex gap-3">
              <button disabled={selected.estado === 'aceptado' || accept.isPending} onClick={() => accept.mutate(selected.id)} className="flex-1 rounded-xl bg-[var(--primary)] px-4 py-2.5 text-sm font-medium text-white hover:bg-[var(--primary-dark)] disabled:opacity-60">
                {selected.estado === 'aceptado' ? 'Ya aceptada' : accept.isPending ? 'Aceptando...' : 'Aceptar coincidencia'}
              </button>
              <button onClick={() => setSelected(null)} className="rounded-xl border border-[var(--border)] px-4 py-2.5 text-sm">Cerrar</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
