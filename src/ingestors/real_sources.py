"""Contratos de ingesta real (Track 4, go/no-go datos reales).

Define interfaces y metadatos de procedencia para conectar fuentes reales
(MAPA/MITMA/partners/carga operativa) sin mezclar con datos sintéticos.
No inventa datos reales; solo estructura el contrato de integración.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol


@dataclass(frozen=True)
class SourceProvenance:
    """Procedencia obligatoria por registro/lote (P1)."""

    tipo: str  # observado | estimado | sintetico | simulado
    fuente: str  # ej: "MAPA", "MITMA", "partner:X", "seed:42"
    fecha_observacion: str | None = None  # ISO-8601
    metodo: str | None = None  # heurística/modelo/regla
    version: str | None = None
    licencia: str | None = None
    notas: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "tipo": self.tipo,
            "fuente": self.fuente,
            "fecha_observacion": self.fecha_observacion,
            "metodo": self.metodo,
            "version": self.version,
            "licencia": self.licencia,
            "notas": self.notas,
        }


@dataclass
class IngestionBatch:
    """Lote de ingesta con procedencia y trazabilidad."""

    source: str
    entity: str  # productores | transportistas | ofertas | demandas | municipios
    records: list[dict[str, Any]] = field(default_factory=list)
    provenance: SourceProvenance | None = None
    ingested_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    correlation_id: str | None = None


class RealSourceIngestor(Protocol):
    """Interfaz para ingestas reales. Implementaciones deben no inventar datos."""

    source_name: str

    def fetch(self, **kwargs: Any) -> IngestionBatch:
        """Obtiene lote desde fuente real/configurada. Debe fallar explícito si no hay credenciales/fuente."""
        ...

    def validate(self, batch: IngestionBatch) -> list[str]:
        """Devuelve lista de errores de validación; vacía si ok."""
        ...


def validate_provenance(p: SourceProvenance) -> list[str]:
    errors: list[str] = []
    if p.tipo not in {"observado", "estimado", "sintetico", "simulado"}:
        errors.append(f"tipo inválido: {p.tipo}")
    if not p.fuente or not p.fuente.strip():
        errors.append("fuente requerida")
    if p.tipo == "observado" and not p.fecha_observacion:
        errors.append("observado requiere fecha_observacion")
    return errors
