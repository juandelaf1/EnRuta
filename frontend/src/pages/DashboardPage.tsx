import { useQuery } from '@tanstack/react-query'
import { AlertCircle, Package, Route, Truck, Leaf, ArrowRight, BarChart3, Factory } from 'lucide-react'
import { Link } from 'react-router-dom'
import { getApiError } from '../lib/api'
import { services } from '../lib/services'
import { useAuth } from '../features/auth/AuthContext'

function Stat({ label, value, icon: Icon, tone }: { label: string; value: string | number; icon: any; tone: string }) {
  return (
    <div className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between text-sm text-[var(--muted)]">
        <span>{label}</span>
        <span className={`rounded-lg p-2 ${tone}`}><Icon className="h-4 w-4" /></span>
      </div>
      <div className="mt-3 text-3xl font-semibold">{value}</div>
    </div>
  )
}

function Step({ n, title, text, to, cta }: { n: number; title: string; text: string; to: string; cta: string }) {
  return (
    <div className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
      <div className="flex items-center gap-3">
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[var(--primary)] text-sm font-semibold text-white">{n}</span>
        <h3 className="font-medium">{title}</h3>
      </div>
      <p className="mt-3 text-sm text-[var(--muted)]">{text}</p>
      <Link to={to} className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-[var(--primary-dark)] hover:underline">
        {cta} <ArrowRight className="h-4 w-4" />
      </Link>
    </div>
  )
}

export function DashboardPage() {
  const { user } = useAuth()
  const { data, isLoading, error } = useQuery({ queryKey: ['analytics-overview'], queryFn: services.analytics.overview })
  const k = data?.kpis
  const isAdmin = user?.tipo === 'admin'

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-[var(--border)] bg-gradient-to-r from-[var(--primary-dark)] to-[var(--primary)] p-6 text-white shadow-sm">
        <div className="flex items-center gap-2 text-sm text-white/80"><Leaf className="h-4 w-4" /> Logística colaborativa rural</div>
        <h1 className="mt-2 text-2xl font-semibold">EnRuta</h1>
        <p className="mt-2 max-w-2xl text-sm text-white/90">
          {isAdmin
            ? 'Vista operativa global: ofertas, demandas, matches, impacto y analítica de la plataforma.'
            : 'Conecta capacidad de transporte y necesidades de envío. Revisa tus matches, ahorro estimado y CO₂.'}
        </p>
      </div>

      {error && <div className="flex items-center gap-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(error)}</div>}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label={isAdmin ? 'Ofertas activas' : 'Mis ofertas activas'} value={isLoading ? '…' : k?.ofertas_activas ?? 0} icon={Truck} tone="bg-blue-50 text-blue-700" />
        <Stat label={isAdmin ? 'Demandas activas' : 'Mis demandas activas'} value={isLoading ? '…' : k?.demandas_activas ?? 0} icon={Package} tone="bg-green-50 text-green-700" />
        <Stat label="Matches" value={isLoading ? '…' : k?.matches ?? 0} icon={Route} tone="bg-amber-50 text-amber-700" />
        <Stat label="CO₂ evitado" value={isLoading ? '…' : `${(k?.co2_evitado_kg ?? 0).toFixed(0)} kg`} icon={Leaf} tone="bg-emerald-50 text-emerald-700" />
        {isAdmin && <Stat label="Productores" value={isLoading ? '…' : k?.productores ?? 0} icon={Factory} tone="bg-slate-50 text-slate-700" />}
        {isAdmin && <Stat label="Transportistas" value={isLoading ? '…' : k?.transportistas ?? 0} icon={Truck} tone="bg-cyan-50 text-cyan-700" />}
        <Stat label="Ahorro estimado" value={isLoading ? '…' : `${(k?.ahorro_eur ?? 0).toFixed(0)} €`} icon={BarChart3} tone="bg-lime-50 text-lime-700" />
      </div>

      <div>
        <h2 className="mb-3 text-lg font-semibold">Cómo usar EnRuta</h2>
        <div className="grid gap-4 md:grid-cols-3">
          <Step n={1} title="Crea oferta o demanda" text="Transportista: publica ruta y capacidad. Productor: publica origen, destino, kg y producto." to="/ofertas" cta="Ir a ofertas" />
          <Step n={2} title="Revisa matches" text="El motor calcula coincidencias por desvío, capacidad y urgencia. Revisa score, ahorro y CO₂." to="/matches" cta="Ver matches" />
          <Step n={3} title="Analiza y visualiza" text="Usa analítica para ver tendencias y el mapa para entender cobertura y rutas." to="/analitica" cta="Abrir analítica" />
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <h2 className="font-medium">Impacto estimado</h2>
          <p className="mt-2 text-sm text-[var(--muted)]">CO₂ evitado estimado: <span className="font-semibold text-[var(--primary-dark)]">{(k?.co2_evitado_kg ?? 0).toFixed(1)} kg</span>. Cifras estimadas por el motor, no contabilidad observada.</p>
        </div>
        <div className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
          <h2 className="font-medium">Estado de datos</h2>
          <p className="mt-2 text-sm text-[var(--muted)]">
            <span className="font-medium text-amber-700">Demo/sintético</span> salvo base municipal curada. Procedencia etiquetada en evolución; ver <code>docs/DATASET_CALIBRADO.md</code> y <code>docs/PILOT_GO_NO_GO.md</code>.
          </p>
        </div>
      </div>
    </div>
  )
}
