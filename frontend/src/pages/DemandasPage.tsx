import { useState } from 'react'
import { Link } from 'react-router-dom'
import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertCircle, Search } from 'lucide-react'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { getApiError, getApiFieldErrors } from '../lib/api'
import { services } from '../lib/services'
import { useAuth } from '../features/auth/AuthContext'
import type { Demanda } from '../types'

const schema = z.object({
  origen_localidad: z.string().min(1, 'Requerido').max(120),
  origen_lat: z.number().min(-90).max(90),
  origen_lon: z.number().min(-180).max(180),
  destino_localidad: z.string().min(1, 'Requerido').max(120),
  destino_lat: z.number().min(-90).max(90),
  destino_lon: z.number().min(-180).max(180),
  kg: z.number().gt(0, 'Debe ser > 0').max(100000),
  producto: z.string().min(1, 'Requerido').max(120),
  urgente: z.number().int().min(0).max(1),
})
type FormValues = z.infer<typeof schema>
const defaults: FormValues = { origen_localidad: '', origen_lat: 40.4168, origen_lon: -3.7038, destino_localidad: '', destino_lat: 41.3874, destino_lon: 2.1686, kg: 100, producto: '', urgente: 0 }

export function DemandasPage() {
  const { user } = useAuth()
  const qc = useQueryClient()
  const [activas, setActivas] = useState(true)
  const [offset, setOffset] = useState(0)
  const [geoMsg, setGeoMsg] = useState<string | null>(null)
  const limit = 20
  const { register, handleSubmit, reset, watch, setValue, formState: { errors }, setError } = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: defaults })
  const demandas = useQuery({ queryKey: ['demandas', { activas, limit, offset }], queryFn: () => services.demandas.list({ activas, limit, offset }) })
  const create = useMutation({
    mutationFn: (values: FormValues) => services.demandas.create(values),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['demandas'] }); reset(defaults) },
    onError: (e) => { const fe = getApiFieldErrors(e); for (const [k,msg] of Object.entries(fe)) setError(k as any, { message: msg }); setError('root', { message: getApiError(e) }); },
  })
  const canCreate = user?.tipo === 'productor' || user?.tipo === 'ambos'

  const geocodeField = async (kind: 'origen' | 'destino') => {
    const q = watch(kind === 'origen' ? 'origen_localidad' : 'destino_localidad')
    if (!q || q.trim().length < 2) { setGeoMsg('Escribe una localidad primero.'); return }
    setGeoMsg('Buscando coordenadas...')
    try {
      const res = await services.geo.geocode(q)
      const first = res.results?.[0]
      if (!first) { setGeoMsg('No se encontraron coordenadas.'); return }
      if (kind === 'origen') { setValue('origen_lat', first.lat, { shouldValidate: true }); setValue('origen_lon', first.lon, { shouldValidate: true }) }
      else { setValue('destino_lat', first.lat, { shouldValidate: true }); setValue('destino_lon', first.lon, { shouldValidate: true }) }
      setGeoMsg(`${kind}: ${first.label}`)
    } catch (e) { setGeoMsg(getApiError(e)) }
  }

  const field = (name: keyof FormValues, label: string, type = 'text', step?: string) => (
    <label className="block text-sm"><span className="mb-1 block text-[var(--muted)]">{label}</span><input className="w-full rounded-lg border border-[var(--border)] px-3 py-2" type={type} step={step} {...register(name, type === 'number' ? { valueAsNumber: true } : undefined)} />{errors[name] && <p className="mt-1 text-xs text-red-600">{String(errors[name]?.message)}</p>}</label>
  )

  return (
    <div className="space-y-6">
      <div><h1 className="text-2xl font-semibold">Necesidades de transporte</h1><p className="text-sm text-[var(--muted)]">Publica lo que necesitas transportar para encontrar capacidad compatible.</p></div>
      <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
        <form className="space-y-3 rounded-2xl border border-[var(--border)] bg-white p-5" onSubmit={handleSubmit((v) => create.mutate(v))}>
          <h2 className="font-medium">Publicar necesidad</h2>
          {!canCreate && <p className="text-sm text-amber-700">Tu rol no permite crear demandas.</p>}
          <div className="space-y-2">
            {field('origen_localidad', 'Origen')}
            <button type="button" onClick={() => geocodeField('origen')} className="inline-flex items-center gap-1 text-xs text-[var(--primary-dark)] hover:underline"><Search className="h-3 w-3" /> Buscar coords origen</button>
          </div>
          <div className="space-y-2">
            {field('destino_localidad', 'Destino')}
            <button type="button" onClick={() => geocodeField('destino')} className="inline-flex items-center gap-1 text-xs text-[var(--primary-dark)] hover:underline"><Search className="h-3 w-3" /> Buscar coords destino</button>
          </div>
          {geoMsg && <p className="text-xs text-[var(--muted)]">{geoMsg}</p>}
          {field('producto', 'Producto')}
          <div className="grid grid-cols-2 gap-3">
            {field('origen_lat', 'Lat origen', 'number', 'any')}{field('origen_lon', 'Lon origen', 'number', 'any')}
            {field('destino_lat', 'Lat destino', 'number', 'any')}{field('destino_lon', 'Lon destino', 'number', 'any')}
            {field('kg', 'Kg', 'number', 'any')}
          </div>
          <label className="block text-sm"><span className="mb-1 block text-[var(--muted)]">Urgente</span>
            <select className="w-full rounded-lg border border-[var(--border)] px-3 py-2" {...register('urgente', { valueAsNumber: true })}><option value={0}>No</option><option value={1}>Sí</option></select>
          </label>
          {errors.root?.message && <div className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{errors.root.message}</div>}
          <button disabled={!canCreate || create.isPending} className="w-full rounded-lg bg-[var(--primary)] px-4 py-2 font-medium text-white disabled:opacity-60">{create.isPending ? 'Guardando...' : 'Publicar necesidad'}</button>
        </form>
        <div className="overflow-auto rounded-2xl border border-[var(--border)] bg-white p-5">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-medium">Listado</h2>
            <div className="flex items-center gap-2 text-sm">
              <label className="flex items-center gap-2"><input type="checkbox" checked={activas} onChange={(e) => { setActivas(e.target.checked); setOffset(0) }} /> Activas</label>
              <button className="rounded border px-2 py-1" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - limit))}>Anterior</button>
              <button className="rounded border px-2 py-1" disabled={(demandas.data?.length ?? 0) < limit} onClick={() => setOffset(offset + limit)}>Siguiente</button>
            </div>
          </div>
          {demandas.isLoading && <p className="text-sm text-[var(--muted)]">Cargando demandas...</p>}
          {demandas.error && <div className="flex items-center gap-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(demandas.error)}</div>}
          {!demandas.isLoading && !demandas.error && !(demandas.data?.length) && <p className="text-sm text-[var(--muted)]">No hay necesidades publicadas para este filtro.</p>}
          {!!demandas.data?.length && <table className="w-full text-sm"><thead className="text-left text-[var(--muted)]"><tr><th className="py-2">Ruta</th><th>Producto</th><th>Kg</th><th>Urgente</th></tr></thead>
            <tbody>{demandas.data.map((d: Demanda) => <tr key={d.id} className="border-t border-[var(--border)] hover:bg-[var(--surface-soft)]"><td className="py-2"><Link to={`/demandas/${d.id}`} className="font-medium text-[var(--primary-dark)] hover:underline">{d.origen_localidad} → {d.destino_localidad}</Link></td><td>{d.producto}</td><td>{d.kg}</td><td>{d.urgente ? 'Sí' : 'No'}</td></tr>)}</tbody>
          </table>}
        </div>
      </div>
    </div>
  )
}
