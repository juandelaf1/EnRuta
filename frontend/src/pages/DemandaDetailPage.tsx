import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { AlertCircle, ArrowLeft, Info, MapPin, Package } from 'lucide-react'
import { getApiError } from '../lib/api'
import { services } from '../lib/services'

function Field({ label, value }: { label: string; value: React.ReactNode }) {
  return <div className="rounded-xl bg-[var(--surface-soft)] p-3"><div className="text-xs text-[var(--muted)]">{label}</div><div className="mt-1 text-sm font-medium">{value ?? '—'}</div></div>
}

export function DemandaDetailPage() {
  const id = Number(useParams().id)
  const { data: d, isLoading, error } = useQuery({ queryKey: ['demanda', id], queryFn: () => services.demandas.get(id), enabled: Number.isFinite(id) })

  return (
    <div className="space-y-6">
      <Link to="/demandas" className="inline-flex items-center gap-1 text-sm text-[var(--muted)] hover:text-[var(--text)]"><ArrowLeft className="h-4 w-4" /> Volver a necesidades</Link>
      {isLoading && <p className="text-sm text-[var(--muted)]">Cargando necesidad...</p>}
      {error && <div className="flex items-center gap-2 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(error)}</div>}
      {d && (
        <>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2 text-sm text-[var(--muted)]"><Package className="h-4 w-4" /> Necesidad de transporte</div>
              <h1 className="mt-1 text-2xl font-semibold">Demanda #{d.id}</h1>
              <p className="text-sm text-[var(--muted)]">{d.origen_localidad} → {d.destino_localidad}</p>
            </div>
            <span className={`rounded-full px-3 py-1 text-xs font-medium ${d.activa ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-700'}`}>{d.activa ? 'Activa' : 'Inactiva'}</span>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <Field label="Origen" value={<><MapPin className="mr-1 inline h-3.5 w-3.5" />{d.origen_localidad}</>} />
            <Field label="Destino" value={<><MapPin className="mr-1 inline h-3.5 w-3.5" />{d.destino_localidad}</>} />
            <Field label="Producto" value={d.producto} />
            <Field label="Cantidad" value={`${d.kg} kg`} />
            <Field label="Urgente" value={d.urgente ? 'Sí' : 'No'} />
            <Field label="Coste EnRuta est." value={d.coste_enruta_eur != null ? `${d.coste_enruta_eur} €` : 'No disponible'} />
            <Field label="Coste tradicional est." value={d.coste_tradicional_eur != null ? `${d.coste_tradicional_eur} €` : 'No disponible'} />
            <Field label="Ahorro potencial" value={d.ahorro_eur != null ? `${d.ahorro_eur} €` : 'No disponible'} />
            <Field label="Productor ID" value={d.productor_id} />
            <Field label="Coordenadas origen" value={`${d.origen_lat}, ${d.origen_lon}`} />
            <Field label="Coordenadas destino" value={`${d.destino_lat}, ${d.destino_lon}`} />
          </div>

          <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            <div className="flex items-center gap-1 font-medium"><Info className="h-3.5 w-3.5" /> Procedencia y estimaciones</div>
            <p className="mt-1">Procedencia: {d.procedencia || 'no indicada'}. Los costes y ahorros son orientativos, no precios finales ni ahorros garantizados.</p>
          </div>
        </>
      )}
    </div>
  )
}
