import { describe, expect, it } from "vitest";
import axios from "axios";
import { getApiError } from "./api";

describe("getApiError", () => {
  it("returns fallback for unknown errors", () => {
    expect(getApiError("boom")).toBe("Error inesperado");
  });

  it("returns detail string from axios error", () => {
    const err = new axios.AxiosError("Request failed", "ERR_BAD_REQUEST", undefined, undefined, {
      data: { detail: "No autorizado" },
      status: 401,
      statusText: "Unauthorized",
      headers: {},
      config: { headers: new axios.AxiosHeaders() } as any,
    } as any);
    expect(getApiError(err)).toBe("No autorizado");
  });
});
