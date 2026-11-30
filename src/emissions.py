"""Cálculo de emisiones CO2 (estimado, versión explícita).

Producción: factores configurables y procedencia clara. Los valores por defecto
son heurísticos y deben calibrarse con fuentes (MITECO/MITMA/factor operador)
antes de usarlos como KPI operativo.
"""
from __future__ import annotations

import os

# Heurístico legacy: mantiene compatibilidad con resultados históricos.
# Equivale a 0.0078 kgCO2/km (placeholder, pendiente calibración).
LEGACY_CO2_KG_PER_KM = 0.0078
DEFAULT_CO2_FACTOR_VERSION = "co2-heuristic-v1"


def co2_kg_per_km() -> float:
    raw = os.getenv("ENRUTA_CO2_KG_PER_KM", "").strip()
    if raw:
        try:
            val = float(raw)
            if val >= 0:
                return val
        except ValueError:
            pass
    return LEGACY_CO2_KG_PER_KM


def estimate_co2_kg(distance_km: float, *, factor_kg_per_km: float | None = None) -> dict:
    """Estima CO2 evitado/emitted para una distancia. Devuelve valor + procedencia."""
    factor = co2_kg_per_km() if factor_kg_per_km is None else float(factor_kg_per_km)
    distance = max(0.0, float(distance_km or 0.0))
    kg = round(distance * factor, 2)
    return {
        "co2_kg": kg,
        "factor_kg_per_km": factor,
        "factor_version": DEFAULT_CO2_FACTOR_VERSION,
        "procedencia": "estimado:heuristica_factor_emision",
        "calibrado": False,
    }