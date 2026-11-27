import { useEffect, useRef } from "react";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

export type MapPoint = {
  id: string | number;
  lat: number;
  lon: number;
  label: string;
  kind: "oferta" | "demanda" | "match";
};

const COLORS: Record<MapPoint["kind"], string> = {
  oferta: "#2563eb",
  demanda: "#16a34a",
  match: "#ea580c",
};

export function MapView({ points }: { points: MapPoint[] }) {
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
    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    const valid = points.filter(
      (p) => Number.isFinite(p.lat) && Number.isFinite(p.lon),
    );
    valid.forEach((p) => {
      const el = document.createElement("div");
      el.style.width = "12px";
      el.style.height = "12px";
      el.style.borderRadius = "9999px";
      el.style.background = COLORS[p.kind];
      el.style.border = "2px solid white";
      el.style.boxShadow = "0 0 0 1px rgba(0,0,0,.2)";
      el.title = p.label;
      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([p.lon, p.lat])
        .setPopup(new maplibregl.Popup({ offset: 12 }).setText(p.label))
        .addTo(map);
      markersRef.current.push(marker);
    });

    if (valid.length > 0) {
      const bounds = new maplibregl.LngLatBounds();
      valid.forEach((p) => bounds.extend([p.lon, p.lat]));
      map.fitBounds(bounds, { padding: 40, maxZoom: 12, duration: 0 });
    }
  }, [points]);

  return (
    <div
      ref={containerRef}
      className="h-[420px] w-full overflow-hidden rounded-2xl border border-[var(--border)]"
    />
  );
}
