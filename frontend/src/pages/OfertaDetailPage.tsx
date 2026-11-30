import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { AlertCircle, ArrowLeft, Info, MapPin, Truck } from 'lucide-react'
import { getApiError } from '../lib/api'
import { services } from '../lib/services'

function Field({ label, value }: { label: string; value: React.ReactNode }) {
  return <div className="rounded-xl bg-[var(--surface-soft)] p-3"><div className="text-xs text-[var(--muted)]">{label}</div><div className="mt-1 text-sm font-medium">{value ?? '—'}</div></div>
}

export function OfertaDetailPage() {
  const id = Number(useParams().id)
  const { data: o, isLoading, error } = useQuery({ queryKey: ['oferta', id], queryFn: () => services.ofertas.get(id), enabled: Number.isFinite(id) })

  return (
    <div className="space-y-6">
      <Link to="/ofertas" className="inline-flex items-center gap-1 text-sm text-[var(--muted)] hover:text-[var(--text)]"><ArrowLeft className="h-4 w-4" /> Volver a capacidad</Link>
      {isLoading && <p className="text-sm text-[var(--muted)]">Cargando oferta...</p>}
      {error && <div className="flex items-center gap-2 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(error)}</div>}
      {o && (
        <>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2 text-sm text-[var(--muted)]"><Truck className="h-4 w-4" /> Capacidad de transporte</div>
              <h1 className="mt-1 text-2xl font-semibold">Oferta #{o.id}</h1>
              <p className="text-sm text-[var(--muted)]">{o.origen_localidad} → {o.destino_localidad}</p>
            </div>
            <span className={`rounded-full px-3 py-1 text-xs font-medium ${o.activa ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-700'}`}>{o.activa ? 'Activa' : 'Inactiva'}</span>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <Field label="Origen" value={<><MapPin className="mr-1 inline h-3.5 w-3.5" />{o.origen_localidad}</>} />
            <Field label="Destino" value={<><MapPin className="mr-1 inline h-3.5 w-3.5" />{o.destino_localidad}</>} />
            <Field label="Fecha" value={o.fecha || 'No indicada'} />
            <Field label="Capacidad disponible" value={`${o.capacidad_disponible_kg} kg`} />
            <Field label="Precio sugerido" value={`${o.precio_sugerido} €`} />
            <Field label="Ingreso estimado" value={o.ingreso_estimado_eur != null ? `${o.ingreso_estimado_eur} € (est.)` : 'No disponible'} />
            <Field label="Coordenadas origen" value={`${o.origen_lat}, ${o.origen_lon}`} />
            <Field label="Coordenadas destino" value={`${o.destino_lat}, ${o.destino_lon}`} />
            <Field label="Transportista ID" value={o.transportista_id} />
          </div>

          <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            <div className="flex items-center gap-1 font-medium"><Info className="h-3.5 w-3.5" /> Procedencia y estimaciones</div>
            <p className="mt-1">Procedencia: {o.procedencia || 'no indicada'}. Los importes marcados como estimados son orientativos y no constituyen precio final.</p>
          </div>
        </>
      )}
    </div>
  )
}
