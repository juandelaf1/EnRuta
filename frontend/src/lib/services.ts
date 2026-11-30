import { api } from "./api";
import type {
  DemandaResponse,
  MatchResponse,
  MatchRunResponse,
  OfertaResponse,
} from "./api-types";

export const services = {
  ofertas: {
    list: async (params?: { activas?: boolean; limit?: number; offset?: number }) =>
      (await api.get<OfertaResponse[]>("/ofertas", { params })).data,
    get: async (id: number) => (await api.get<OfertaResponse>(`/ofertas/${id}`)).data,
    create: async (payload: unknown) =>
      (await api.post<OfertaResponse>("/ofertas", payload)).data,
  },
  demandas: {
    list: async (params?: { activas?: boolean; limit?: number; offset?: number }) =>
      (await api.get<DemandaResponse[]>("/demandas", { params })).data,
    get: async (id: number) => (await api.get<DemandaResponse>(`/demandas/${id}`)).data,
    create: async (payload: unknown) =>
      (await api.post<DemandaResponse>("/demandas", payload)).data,
  },
  matches: {
    list: async () => (await api.get<MatchResponse[]>("/matches")).data,
    accept: async (id: number) => (await api.post(`/matches/${id}/accept`)).data,
    run: async (payload?: { scope?: string; idempotency_key?: string }) =>
      (await api.post<MatchRunResponse>("/matches/run", payload ?? {})).data,
    listRuns: async () => (await api.get<MatchRunResponse[]>("/matches/runs")).data,
    getRun: async (id: number) =>
      (await api.get<MatchRunResponse>(`/matches/runs/${id}`)).data,
  },
  geo: {
    geocode: async (q: string) =>
      (await api.get<{ query: string; results: { label: string; lat: number; lon: number }[] }>("/geo/geocode", { params: { q, limit: 5 } })).data,
  },
  analytics: {
    overview: async () =>
      (await api.get<{
        role: string;
        kpis: { ofertas_activas: number; demandas_activas: number; matches: number; co2_evitado_kg: number; ahorro_eur: number; productores: number | null; transportistas: number | null };
        charts: {
          productores_por_provincia: { label: string; value: number }[];
          transportistas_por_provincia: { label: string; value: number }[];
          tipos_productor: { label: string; value: number }[];
          distribucion_scores: { label: string; value: number }[];
          top_rutas: { label: string; matches: number; avg_score: number; co2: number }[];
          top_co2: { label: string; co2: number; score: number }[];
        };
      }>("/analytics/overview")).data,
  },
};
