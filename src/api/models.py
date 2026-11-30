from typing import Literal

from pydantic import BaseModel, EmailStr, Field


# --- Usuarios ---
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    nombre: str = Field(min_length=1, max_length=120)
    telefono: str | None = Field(default="", max_length=40)
    provincia_id: int = Field(default=0, ge=0)
    tipo: Literal["transportista", "productor", "ambos"] = "transportista"


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    nombre: str
    tipo: str
    telefono: str
    provincia_id: int


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# --- Ofertas ---
class OfertaCreate(BaseModel):
    origen_localidad: str = Field(min_length=1, max_length=120)
    origen_lat: float = Field(ge=-90, le=90)
    origen_lon: float = Field(ge=-180, le=180)
    destino_localidad: str = Field(min_length=1, max_length=120)
    destino_lat: float = Field(ge=-90, le=90)
    destino_lon: float = Field(ge=-180, le=180)
    fecha: str = Field(default="", max_length=40)
    capacidad_disponible_kg: float = Field(gt=0, le=100000)
    precio_sugerido: float = Field(default=0, ge=0, le=1_000_000)
    procedencia_tipo: str = Field(default="estimado", pattern="^(observado|estimado|sintetico|simulado|mixto|real_node|calibrated_synthetic)$")
    source_id: int | None = None
    observed_at: str | None = None
    model_version: str | None = None


class OfertaResponse(BaseModel):
    id: int
    transportista_id: int
    origen_localidad: str
    origen_lat: float
    origen_lon: float
    destino_localidad: str
    destino_lat: float
    destino_lon: float
    fecha: str
    capacidad_disponible_kg: float
    precio_sugerido: float
    activa: int
    ingreso_estimado_eur: float | None = None
    procedencia: str = "estimado (pricing_heuristico)"
    procedencia_tipo: str | None = "estimado"
    source_id: int | None = None
    observed_at: str | None = None
    model_version: str | None = None


class OfertaPublicResponse(BaseModel):
    """Resumen público para descubrimiento. Sin IDs internos de propietario ni coordenadas exactas."""

    id: int
    origen_localidad: str
    origen_lat_aprox: float
    origen_lon_aprox: float
    destino_localidad: str
    destino_lat_aprox: float
    destino_lon_aprox: float
    fecha: str
    capacidad_disponible_kg: float
    activa: int
    procedencia: str = "estimado (pricing_heuristico)"
    procedencia_tipo: str | None = "estimado"
    source_id: int | None = None
    observed_at: str | None = None
    model_version: str | None = None


# --- Demandas ---
class DemandaCreate(BaseModel):
    origen_localidad: str = Field(min_length=1, max_length=120)
    origen_lat: float = Field(ge=-90, le=90)
    origen_lon: float = Field(ge=-180, le=180)
    destino_localidad: str = Field(min_length=1, max_length=120)
    destino_lat: float = Field(ge=-90, le=90)
    destino_lon: float = Field(ge=-180, le=180)
    kg: float = Field(gt=0, le=100000)
    producto: str = Field(min_length=1, max_length=120)
    urgente: Literal[0, 1] = 0
    procedencia_tipo: str = Field(default="estimado", pattern="^(observado|estimado|sintetico|simulado|mixto|real_node|calibrated_synthetic)$")
    source_id: int | None = None
    observed_at: str | None = None
    model_version: str | None = None


class DemandaResponse(BaseModel):
    id: int
    productor_id: int
    origen_localidad: str
    origen_lat: float
    origen_lon: float
    destino_localidad: str
    destino_lat: float
    destino_lon: float
    kg: float
    producto: str
    urgente: int
    activa: int
    coste_enruta_eur: float | None = None
    coste_tradicional_eur: float | None = None
    ahorro_eur: float | None = None
    procedencia: str = "estimado (pricing_heuristico)"
    procedencia_tipo: str | None = "estimado"
    source_id: int | None = None
    observed_at: str | None = None
    model_version: str | None = None


class DemandaPublicResponse(BaseModel):
    """Resumen público para descubrimiento. Sin IDs internos de propietario ni coordenadas exactas."""

    id: int
    origen_localidad: str
    origen_lat_aprox: float
    origen_lon_aprox: float
    destino_localidad: str
    destino_lat_aprox: float
    destino_lon_aprox: float
    kg: float
    producto: str
    urgente: int
    activa: int
    procedencia: str = "estimado (pricing_heuristico)"
    procedencia_tipo: str | None = "estimado"
    source_id: int | None = None
    observed_at: str | None = None
    model_version: str | None = None


# --- Matches ---
class MatchResponse(BaseModel):
    id: int
    oferta_id: int
    demanda_id: int
    ahorro_estimado: float
    co2_evitado_kg: float
    score: float | None = 0
    estado: str = "pendiente"
    coste_enruta_eur: float | None = None
    coste_tradicional_eur: float | None = None
    ahorro_eur: float | None = None
    ingreso_transportista_eur: float | None = None
    procedencia: str = "estimado (haversine*1.3, pricing_heuristico)"
    procedencia_tipo: str | None = "estimado"
    source_id: int | None = None
    observed_at: str | None = None
    model_version: str | None = None
    status_updated_at: str | None = None
    accepted_at: str | None = None
    delivered_at: str | None = None
    cancelled_at: str | None = None


class MatchAccept(BaseModel):
    match_id: int


class MatchStatusUpdate(BaseModel):
    estado: str = Field(pattern="^(pendiente|aceptado|asignado|en_transito|entregado|incidencia|cancelado)$")


class MatchRunRequest(BaseModel):
    scope: str = "global"
    idempotency_key: str | None = None
    max_detour_pct: float = 20
    max_detour_km: float = 50
    top_k: int = 2000


class MatchRunResponse(BaseModel):
    id: int
    status: str
    scope: str
    idempotency_key: str | None = None
    created_by: int | None = None
    params_json: str | dict | None = None
    result_json: str | dict | None = None
    error: str | None = None
    created_at: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    procedencia: str = "operacional:match_run"


# --- Evaluación stateless (acoplamiento Poolar L1) ---
class OfertaEval(BaseModel):
    id: int
    origen_localidad: str = ""
    origen_lat: float = Field(ge=-90, le=90)
    origen_lon: float = Field(ge=-180, le=180)
    destino_localidad: str = ""
    destino_lat: float = Field(ge=-90, le=90)
    destino_lon: float = Field(ge=-180, le=180)
    capacidad_disponible_kg: float = Field(gt=0, le=100000)
    transportista: str = ""
    capacidad_kg: float = Field(default=0, ge=0, le=100000)
    fecha: str = ""


class DemandaEval(BaseModel):
    id: int
    origen_localidad: str = ""
    origen_lat: float = Field(ge=-90, le=90)
    origen_lon: float = Field(ge=-180, le=180)
    destino_localidad: str = ""
    destino_lat: float = Field(ge=-90, le=90)
    destino_lon: float = Field(ge=-180, le=180)
    kg: float = Field(gt=0, le=100000)
    producto: str = ""
    productor: str = ""
    urgente: int = Field(default=0, ge=0, le=1)


class MatchEvaluateRequest(BaseModel):
    ofertas: list[OfertaEval] = Field(default_factory=list, max_length=500)
    demandas: list[DemandaEval] = Field(default_factory=list, max_length=500)
    max_detour_pct: float = Field(default=20, ge=0, le=100)
    max_detour_km: float = Field(default=50, ge=0, le=500)
    top_k: int = Field(default=500, ge=1, le=2000)
    include_weather: bool = False


class MatchEvalResult(BaseModel):
    oferta_id: int
    demanda_id: int
    score: float
    extra_km: float
    detour_pct: float
    ruta_original_km: float
    ahorro_co2_kg: float
    capacidad_usada_pct: float
    fuente: str
    ruta: str = ""
    producto: str = ""
    procedencia: str = "estimado (haversine*1.3, motor simulacion-sobre-base-real)"
    procedencia_detalle: dict[str, str] | None = None
    # Coste/ahorro desglosado (estimado, L1)
    coste_enruta_eur: float | None = None
    coste_tradicional_eur: float | None = None
    ahorro_eur: float | None = None
    ahorro_pct: float | None = None
    ingreso_transportista_eur: float | None = None
    # Clima por match (opcional, include_weather=true; procedencia externa)
    weather_hazard: str | None = None
    recomendacion_clima: str | None = None
    weather_penalty_pct: float | None = None
    weather_summary: str | None = None
    weather_fuente: str | None = None
    weather_procedencia: str | None = None


class MatchEvaluateResponse(BaseModel):
    contract_version: str = "logistics-l1/0.1"
    matches: list[MatchEvalResult]
    count: int
    procedencia: str = "estimado; actores/datos pueden ser simulados segun origen"
    # Additive ecosystem envelope fields (backward-compatible)
    capability_id: Optional[str] = "logistics.evaluate_matches"
    correlation_id: Optional[str] = None
    status: Optional[str] = "ok"
    data_status: Optional[str] = "estimated"
    provenance: Optional[dict] = None
    result: Optional[dict] = None
    warnings: Optional[List[dict]] = None
    errors: Optional[List[dict]] = None

    class Config:
        extra = "allow"


# --- Reportes climáticos ---
class ReporteClimaticoCreate(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    temperatura_c: float | None = Field(default=None, ge=-100, le=80)
    precipitacion_mm_h: float | None = Field(default=None, ge=0, le=500)
    viento_kmh: float | None = Field(default=None, ge=0, le=500)
    visibilidad_km: float | None = Field(default=None, ge=0, le=100)
    nota: str = Field(default="", max_length=500)


class ReporteClimaticoResponse(BaseModel):
    id: int
    usuario_id: int
    lat: float
    lon: float
    temperatura_c: float | None
    precipitacion_mm_h: float | None
    viento_kmh: float | None
    alerta: str
    estado: str
    nota: str
    procedencia: str = "observado:reporte_usuario"


# --- Provincias ---
class ProvinciaResponse(BaseModel):
    id: int
    nombre: str
    codigo: str
    comunidad: str
    procedencia: str = "curado:ine_2024_coords"


# --- Provenance ---
class DataSourceCreate(BaseModel):
    source_key: str = Field(min_length=1, max_length=120)
    name: str = Field(min_length=1, max_length=200)
    kind: str = Field(default="externo", max_length=40)
    url: str | None = Field(default=None, max_length=500)
    metadata_json: dict | None = None


class DataSourceResponse(BaseModel):
    id: int
    source_key: str
    name: str
    kind: str
    url: str | None = None
    metadata_json: dict | str | None = None
    created_at: str | None = None


class EntityProvenanceResponse(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    procedencia_tipo: str
    source_id: int | None = None
    source_record_id: str | None = None
    source_url: str | None = None
    observed_at: str | None = None
    model_version: str | None = None
    calibration_ref: str | None = None
    calibration_params_json: dict | str | None = None
    retrieved_at: str | None = None
    created_at: str | None = None
