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
    create: async (payload: unknown) =>
      (await api.post<OfertaResponse>("/ofertas", payload)).data,
  },
  demandas: {
    list: async (params?: { activas?: boolean; limit?: number; offset?: number }) =>
      (await api.get<DemandaResponse[]>("/demandas", { params })).data,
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
};
