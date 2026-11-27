import { useQuery } from '@tanstack/react-query'
import { AlertCircle, Package, Route, Truck } from 'lucide-react'
import { services } from '../lib/services'

function Stat({ label, value, icon: Icon }: { label: string; value: string | number; icon: any }) {
  return (
    <div className="rounded-2xl border border-[var(--border)] bg-white p-5">
      <div className="flex items-center justify-between text-sm text-[var(--muted)]"><span>{label}</span><Icon className="h-4 w-4" /></div>
      <div className="mt-3 text-3xl font-semibold">{value}</div>
    </div>
  )
}

export function DashboardPage() {
  const ofertas = useQuery({ queryKey: ['ofertas', { limit: 100 }], queryFn: () => services.ofertas.list({ limit: 100 }) })
  const demandas = useQuery({ queryKey: ['demandas', { limit: 100 }], queryFn: () => services.demandas.list({ limit: 100 }) })
  const matches = useQuery({ queryKey: ['matches'], queryFn: services.matches.list })

  const loading = ofertas.isLoading || demandas.isLoading || matches.isLoading
  const error = ofertas.error || demandas.error || matches.error
  const ahorro = (matches.data ?? []).reduce((acc, m) => acc + (m.ahorro_eur ?? 0), 0)
  const co2 = (matches.data ?? []).reduce((acc, m) => acc + (m.co2_evitado_kg ?? 0), 0)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Resumen</h1>
        <p className="text-sm text-[var(--muted)]">Visión rápida de la actividad logística. Coste/CO₂ mostrados como estimaciones cuando aplica.</p>
      </div>
      {error && <div className="flex items-center gap-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> Error cargando datos. Reintenta.</div>}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Ofertas activas" value={loading ? '…' : ofertas.data?.length ?? 0} icon={Truck} />
        <Stat label="Demandas activas" value={loading ? '…' : demandas.data?.length ?? 0} icon={Package} />
        <Stat label="Matches" value={loading ? '…' : matches.data?.length ?? 0} icon={Route} />
        <Stat label="Ahorro estimado" value={loading ? '…' : `${ahorro.toFixed(0)} €`} icon={Route} />
      </div>
      <div className="rounded-2xl border border-[var(--border)] bg-white p-5">
        <h2 className="font-medium">Impacto estimado</h2>
        <p className="mt-2 text-sm text-[var(--muted)]">CO₂ evitado estimado: <span className="font-medium text-[var(--text)]">{co2.toFixed(1)} kg</span>. Las cifras dependen del motor de matching y heurísticas de pricing; no son contabilidad observada.</p>
      </div>
    </div>
  )
}