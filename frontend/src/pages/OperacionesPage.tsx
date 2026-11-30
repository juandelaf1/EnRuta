import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { AlertCircle, Package, Route, Truck } from 'lucide-react'
import { getApiError } from '../lib/api'
import { services } from '../lib/services'
import { useAuth } from '../features/auth/AuthContext'

export function OperacionesPage() {
  const { user } = useAuth()
  const ofertas = useQuery({ queryKey: ['ofertas', { limit: 100 }], queryFn: () => services.ofertas.list({ limit: 100 }) })
  const demandas = useQuery({ queryKey: ['demandas', { limit: 100 }], queryFn: () => services.demandas.list({ limit: 100 }) })
  const matches = useQuery({ queryKey: ['matches'], queryFn: services.matches.list })

  const myOfertas = (ofertas.data ?? []).filter((o) => o.transportista_id === user?.id)
  const myDemandas = (demandas.data ?? []).filter((d) => d.productor_id === user?.id)
  const myMatches = matches.data ?? []

  const loading = ofertas.isLoading || demandas.isLoading || matches.isLoading
  const error = ofertas.error || demandas.error || matches.error

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Mis operaciones</h1>
        <p className="text-sm text-[var(--muted)]">Resumen de tu capacidad publicada, necesidades y coincidencias.</p>
      </div>
      {loading && <p className="text-sm text-[var(--muted)]">Cargando...</p>}
      {error && <div className="flex items-center gap-2 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(error)}</div>}

      <section className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
        <div className="mb-3 flex items-center gap-2 font-medium"><Truck className="h-4 w-4 text-[var(--primary)]" /> Mi capacidad ({myOfertas.length})</div>
        {myOfertas.length ? <ul className="space-y-2 text-sm">{myOfertas.map(o => <li key={o.id} className="flex justify-between border-b border-[var(--border)] py-2 last:border-0"><Link className="text-[var(--primary-dark)] hover:underline" to={`/ofertas/${o.id}`}>{o.origen_localidad} → {o.destino_localidad}</Link><span className="text-[var(--muted)]">{o.capacidad_disponible_kg} kg</span></li>)}</ul> : <p className="text-sm text-[var(--muted)]">No has publicado capacidad. <Link to="/ofertas" className="text-[var(--primary)] underline">Publicar</Link></p>}
      </section>

      <section className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
        <div className="mb-3 flex items-center gap-2 font-medium"><Package className="h-4 w-4 text-[var(--primary)]" /> Mis necesidades ({myDemandas.length})</div>
        {myDemandas.length ? <ul className="space-y-2 text-sm">{myDemandas.map(d => <li key={d.id} className="flex justify-between border-b border-[var(--border)] py-2 last:border-0"><Link className="text-[var(--primary-dark)] hover:underline" to={`/demandas/${d.id}`}>{d.origen_localidad} → {d.destino_localidad}</Link><span className="text-[var(--muted)]">{d.producto} · {d.kg} kg</span></li>)}</ul> : <p className="text-sm text-[var(--muted)]">No has publicado necesidades. <Link to="/demandas" className="text-[var(--primary)] underline">Publicar</Link></p>}
      </section>

      <section className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
        <div className="mb-3 flex items-center gap-2 font-medium"><Route className="h-4 w-4 text-[var(--primary)]" /> Mis coincidencias ({myMatches.length})</div>
        {myMatches.length ? <ul className="space-y-2 text-sm">{myMatches.map(m => <li key={m.id} className="flex justify-between border-b border-[var(--border)] py-2 last:border-0"><Link className="text-[var(--primary-dark)] hover:underline" to="/matches">Coincidencia #{m.id}</Link><span className="text-[var(--muted)]">{m.estado} · {m.score?.toFixed(0) ?? '—'} compat.</span></li>)}</ul> : <p className="text-sm text-[var(--muted)]">No hay coincidencias todavía. <Link to="/matches" className="text-[var(--primary)] underline">Buscar</Link></p>}
      </section>
    </div>
  )
}
