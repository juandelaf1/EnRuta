import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle } from "lucide-react";
import { MapView, type MapPoint } from "../components/MapView";
import { services } from "../lib/services";
import { getApiError } from "../lib/api";

export function MapPage() {
  const ofertas = useQuery({ queryKey: ["ofertas", { limit: 100 }], queryFn: () => services.ofertas.list({ limit: 100 }) });
  const demandas = useQuery({ queryKey: ["demandas", { limit: 100 }], queryFn: () => services.demandas.list({ limit: 100 }) });

  const points = useMemo<MapPoint[]>(() => {
    const pts: MapPoint[] = [];
    for (const o of ofertas.data ?? []) {
      pts.push({ id: `o-${o.id}-or`, lat: o.origen_lat, lon: o.origen_lon, label: `Oferta #${o.id} origen: ${o.origen_localidad}`, kind: "oferta" });
      pts.push({ id: `o-${o.id}-dst`, lat: o.destino_lat, lon: o.destino_lon, label: `Oferta #${o.id} destino: ${o.destino_localidad}`, kind: "oferta" });
    }
    for (const d of demandas.data ?? []) {
      pts.push({ id: `d-${d.id}-or`, lat: d.origen_lat, lon: d.origen_lon, label: `Demanda #${d.id} origen: ${d.origen_localidad}`, kind: "demanda" });
      pts.push({ id: `d-${d.id}-dst`, lat: d.destino_lat, lon: d.destino_lon, label: `Demanda #${d.id} destino: ${d.destino_localidad}`, kind: "demanda" });
    }
    return pts;
  }, [ofertas.data, demandas.data]);

  const error = ofertas.error || demandas.error;
  const loading = ofertas.isLoading || demandas.isLoading;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Mapa</h1>
        <p className="text-sm text-[var(--muted)]">Vista geográfica de ofertas (azul) y demandas (verde). Coordenadas según datos registrados.</p>
      </div>
      {error && <div className="flex items-center gap-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"><AlertCircle className="h-4 w-4" /> {getApiError(error)}</div>}
      {loading ? <p className="text-sm text-[var(--muted)]">Cargando mapa...</p> : <MapView points={points} />}
      <p className="text-xs text-[var(--muted)]">El mapa usa tiles de demostración (MapLibre demo style). En producción, configurar tiles/estilo propios.</p>
    </div>
  );
}
