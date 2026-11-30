import { useEffect, useRef } from "react";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
// @ts-ignore Vite worker URL import
import maplibreWorkerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";

let workerSet = false;
if (!workerSet) {
  (maplibregl as any).setWorkerUrl(maplibreWorkerUrl);
  workerSet = true;
}

export type MapPoint = {
  id: string | number;
  lat: number;
  lon: number;
  label: string;
  kind: "oferta" | "demanda" | "match";
};

export type MapLine = {
  id: string | number;
  from: [number, number]; // [lon, lat]
  to: [number, number];
  label: string;
  kind: "oferta" | "demanda" | "match";
};

const COLORS: Record<MapPoint["kind"], string> = {
  oferta: "#2563eb",
  demanda: "#16a34a",
  match: "#ea580c",
};

export function MapView({ points, lines = [] }: { points: MapPoint[]; lines?: MapLine[] }) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: "https://demotiles.maplibre.org/style.json",
      center: [-3.7038, 40.4168],
      zoom: 5,
    });
    map.addControl(new maplibregl.NavigationControl(), "top-right");
    mapRef.current = map;
    return () => {
      markersRef.current.forEach((m) => m.remove());
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const render = () => {
      markersRef.current.forEach((m) => m.remove());
      markersRef.current = [];

      const valid = points.filter((p) => Number.isFinite(p.lat) && Number.isFinite(p.lon));
      valid.forEach((p) => {
        const el = document.createElement("div");
        el.style.width = "14px";
        el.style.height = "14px";
        el.style.borderRadius = "9999px";
        el.style.background = COLORS[p.kind];
        el.style.border = "2px solid white";
        el.style.boxShadow = "0 0 0 1px rgba(0,0,0,.25)";
        el.title = p.label;
        const marker = new maplibregl.Marker({ element: el })
          .setLngLat([p.lon, p.lat])
          .setPopup(new maplibregl.Popup({ offset: 12 }).setText(p.label))
          .addTo(map);
        markersRef.current.push(marker);
      });

      const geojson = {
        type: "FeatureCollection",
        features: lines
          .filter((l) => l.from.every(Number.isFinite) && l.to.every(Number.isFinite))
          .map((l) => ({
            type: "Feature",
            properties: { label: l.label, kind: l.kind, color: COLORS[l.kind] },
            geometry: { type: "LineString", coordinates: [l.from, l.to] },
          })),
      };

      const srcId = "enruta-lines";
      const layerId = "enruta-lines-layer";
      if (map.getLayer(layerId)) map.removeLayer(layerId);
      if (map.getSource(srcId)) map.removeSource(srcId);
      if (geojson.features.length > 0) {
        map.addSource(srcId, { type: "geojson", data: geojson });
        map.addLayer({
          id: layerId,
          type: "line",
          source: srcId,
          paint: {
            "line-color": ["get", "color"],
            "line-width": 3,
            "line-opacity": 0.75,
          },
        });
      }

      const bounds = new maplibregl.LngLatBounds();
      let hasBounds = false;
      valid.forEach((p) => { bounds.extend([p.lon, p.lat]); hasBounds = true; });
      lines.forEach((l) => { if (l.from.every(Number.isFinite)) { bounds.extend(l.from); hasBounds = true; } if (l.to.every(Number.isFinite)) { bounds.extend(l.to); hasBounds = true; } });
      if (hasBounds) map.fitBounds(bounds, { padding: 40, maxZoom: 12, duration: 0 });
    };

    if (map.loaded()) render();
    else map.once("load", render);
  }, [points, lines]);

  return (
    <div ref={containerRef} className="h-[420px] w-full overflow-hidden rounded-2xl border border-[var(--border)]" />
  );
}
