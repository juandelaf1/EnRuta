import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

export const api = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" },
});

let refreshPromise: Promise<string | null> | null = null;

function clearAuthAndRedirect() {
  localStorage.removeItem("enruta_token");
  if (!window.location.pathname.startsWith("/login")) {
    window.location.href = "/login";
  }
}

async function refreshAccessToken(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = api
      .post("/auth/refresh")
      .then((res) => {
        const token = res.data?.access_token as string | undefined;
        if (token) localStorage.setItem("enruta_token", token);
        return token ?? null;
      })
      .catch(() => null)
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("enruta_token");
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    if (!axios.isAxiosError(error)) throw error;
    const status = error.response?.status;
    const original: any = error.config ?? {};
    const url = String(original.url ?? "");
    const isAuthCall =
      url.includes("/auth/login") ||
      url.includes("/auth/register") ||
      url.includes("/auth/refresh");

    if (status === 401 && !original._retry && !isAuthCall) {
      original._retry = true;
      const newToken = await refreshAccessToken();
      if (newToken) {
        original.headers = original.headers ?? {};
        original.headers.Authorization = `Bearer ${newToken}`;
        return api(original);
      }
      clearAuthAndRedirect();
    }
    throw error;
  },
);

export function getApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail))
      return detail.map((d: any) => d.msg ?? JSON.stringify(d)).join(", ");
    return error.message;
  }
  return "Error inesperado";
}

export function getApiFieldErrors(error: unknown): Record<string, string> {
  if (!axios.isAxiosError(error)) return {};
  const detail = error.response?.data?.detail;
  if (!Array.isArray(detail)) return {};
  const out: Record<string, string> = {};
  for (const d of detail) {
    const loc = Array.isArray(d?.loc) ? d.loc : [];
    const field = [...loc].reverse().find((x) => typeof x === "string" && x !== "body");
    if (typeof field === "string" && !out[field]) out[field] = String(d?.msg ?? "Valor inv?lido");
  }
  return out;
}
