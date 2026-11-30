import { useQuery } from '@tanstack/react-query'
import { AlertCircle, BarChart3, Leaf, Package, Route, Truck, Factory } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { getApiError } from '../lib/api'
import { services } from '../lib/services'
import { useAuth } from '../features/auth/AuthContext'

const COLORS = ['#2d5a3d', '#5f8a6b', '#7bc67b', '#3d7a8c', '#c97a3a', '#8b6b4a', '#6a8d73', '#a3b18a']

function Kpi({ label, value, icon: Icon }: { label: string; value: string | number; icon: any }) {
  return (
    <div className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between text-sm text-[var(--muted)]">
        <span>{label}</span><span className="rounded-lg bg-[var(--surface-muted)] p-2 text-[var(--primary-dark)]"><Icon className="h-4 w-4" /></span>
      </div>
      <div className="mt-3 text-2xl font-semibold">{value}</div>
    </div>
  )
}

function ChartCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
      <h3 className="mb-4 text-sm font-semibold text-[var(--primary-dark)]">{title}</h3>
      <div className="h-72">{children}</div>
    </div>
  )
}

export function AnalyticsPage() {
  const { user } = useAuth()
  const { data, isLoading, error } = useQuery({ queryKey: ['analytics-overview'], queryFn: services.analytics.overview })
  const isAdmin = user?.tipo === 'admin'
  const charts = data?.charts
  const k = data?.kpis

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Analítica</h1>
        <p className="text-sm text-[var(--muted)]">
          {isAdmin ? 'Visión global operativa de la plataforma.' : 'Visión de tu actividad y matches.'} Datos estimados/sintéticos salvo base real curada.
        </p>
      </div>

      {isLoading && <p className="text-sm text-[var(--muted)]">Cargando analítica...</p>}
      {error && <div className="flex items-center gap-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(error)}</div>}

      {data && k && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Kpi label="Ofertas activas" value={k.ofertas_activas} icon={Truck} />
            <Kpi label="Demandas activas" value={k.demandas_activas} icon={Package} />
            <Kpi label="Matches" value={k.matches} icon={Route} />
            <Kpi label="CO₂ evitado" value={`${k.co2_evitado_kg.toFixed(0)} kg`} icon={Leaf} />
            {isAdmin && k.productores != null && <Kpi label="Productores" value={k.productores} icon={Factory} />}
            {isAdmin && k.transportistas != null && <Kpi label="Transportistas" value={k.transportistas} icon={Truck} />}
            {isAdmin && <Kpi label="Ahorro estimado" value={`${k.ahorro_eur.toFixed(0)} €`} icon={BarChart3} />}
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            {isAdmin && !!charts?.productores_por_provincia?.length && (
              <ChartCard title="Productores por provincia (top 12)">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.productores_por_provincia}><CartesianGrid strokeDasharray="3 3" stroke="rgba(45,90,61,0.1)" /><XAxis dataKey="label" tick={{fontSize:11}} interval={0} angle={-25} textAnchor="end" height={60} /><YAxis tick={{fontSize:11}} /><Tooltip /><Bar dataKey="value" fill="#3d7a8c" radius={[6,6,0,0]} /></BarChart>
                </ResponsiveContainer>
              </ChartCard>
            )}
            {isAdmin && !!charts?.transportistas_por_provincia?.length && (
              <ChartCard title="Transportistas por provincia (top 12)">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.transportistas_por_provincia}><CartesianGrid strokeDasharray="3 3" stroke="rgba(45,90,61,0.1)" /><XAxis dataKey="label" tick={{fontSize:11}} interval={0} angle={-25} textAnchor="end" height={60} /><YAxis tick={{fontSize:11}} /><Tooltip /><Bar dataKey="value" fill="#2d5a3d" radius={[6,6,0,0]} /></BarChart>
                </ResponsiveContainer>
              </ChartCard>
            )}
            {isAdmin && !!charts?.tipos_productor?.length && (
              <ChartCard title="Tipo de productor">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart><Pie data={charts.tipos_productor} dataKey="value" nameKey="label" innerRadius={60} outerRadius={100} label={({name}) => name}>{charts.tipos_productor.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}</Pie><Tooltip /></PieChart>
                </ResponsiveContainer>
              </ChartCard>
            )}
            {!!charts?.distribucion_scores?.length && (
              <ChartCard title="Distribución de scores de matching">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.distribucion_scores}><CartesianGrid strokeDasharray="3 3" stroke="rgba(45,90,61,0.1)" /><XAxis dataKey="label" tick={{fontSize:11}} /><YAxis tick={{fontSize:11}} /><Tooltip /><Bar dataKey="value" fill="#c97a3a" radius={[6,6,0,0]} /></BarChart>
                </ResponsiveContainer>
              </ChartCard>
            )}
            {!!charts?.top_rutas?.length && (
              <ChartCard title="Rutas más frecuentes">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.top_rutas} layout="vertical" margin={{left:20}}><CartesianGrid strokeDasharray="3 3" stroke="rgba(45,90,61,0.1)" /><XAxis type="number" tick={{fontSize:11}} /><YAxis type="category" dataKey="label" tick={{fontSize:10}} width={140} /><Tooltip /><Bar dataKey="matches" fill="#5f8a6b" radius={[0,6,6,0]} /></BarChart>
                </ResponsiveContainer>
              </ChartCard>
            )}
            {!!charts?.top_co2?.length && (
              <ChartCard title="Top matches por CO₂ evitado">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.top_co2} layout="vertical" margin={{left:20}}><CartesianGrid strokeDasharray="3 3" stroke="rgba(45,90,61,0.1)" /><XAxis type="number" tick={{fontSize:11}} /><YAxis type="category" dataKey="label" tick={{fontSize:10}} width={140} /><Tooltip /><Bar dataKey="co2" fill="#2d5a3d" radius={[0,6,6,0]} /></BarChart>
                </ResponsiveContainer>
              </ChartCard>
            )}
          </div>
        </>
      )}
    </div>
  )
}
