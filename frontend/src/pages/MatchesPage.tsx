import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertCircle } from 'lucide-react'
import { getApiError } from '../lib/api'
import { services } from '../lib/services'
import type { Match } from '../types'

export function MatchesPage() {
  const qc = useQueryClient()
  const matches = useQuery({ queryKey: ['matches'], queryFn: services.matches.list })
  const accept = useMutation({
    mutationFn: (id: number) => services.matches.accept(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['matches'] }),
  })

  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold">Matches</h1><p className="text-sm text-[var(--muted)]">Emparejamientos calculados. Costes y CO₂ son estimaciones (ver procedencia en API).</p></div>
      {accept.error && <div className="flex items-center gap-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(accept.error)}</div>}
      <div className="overflow-auto rounded-2xl border border-[var(--border)] bg-white p-5">
        {matches.isLoading && <p className="text-sm text-[var(--muted)]">Cargando matches...</p>}
        {matches.error && <div className="flex items-center gap-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(matches.error)}</div>}
        {!matches.isLoading && !matches.error && !(matches.data?.length) && <p className="text-sm text-[var(--muted)]">No hay matches para tu usuario.</p>}
        {!!matches.data?.length && (
          <table className="w-full text-sm">
            <thead className="text-left text-[var(--muted)]"><tr><th className="py-2">ID</th><th>Oferta</th><th>Demanda</th><th>Score</th><th>Desvío km</th><th>CO₂ kg</th><th>Ahorro €</th><th>Estado</th><th></th></tr></thead>
            <tbody>
              {matches.data.map((m: Match) => (
                <tr key={m.id} className="border-t border-[var(--border)]">
                  <td className="py-2">{m.id}</td><td>{m.oferta_id}</td><td>{m.demanda_id}</td><td>{m.score?.toFixed(1)}</td><td>{m.ahorro_estimado}</td><td>{m.co2_evitado_kg}</td><td>{m.ahorro_eur ?? '—'}</td><td>{m.estado}</td>
                  <td><button disabled={m.estado === 'aceptado' || accept.isPending} onClick={() => accept.mutate(m.id)} className="rounded-md border border-[var(--border)] px-2 py-1 text-xs hover:bg-[var(--surface-muted)] disabled:opacity-50">Aceptar</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}