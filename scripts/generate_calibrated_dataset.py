#!/usr/bin/env python3
"""Generate a calibrated EnRuta dataset with traceable provenance.

Design goals
------------
- Mix `real_node` records (real locations/entities from open sources) with
  `calibrated_synthetic` records (synthetic offers/demands/matches generated
  from real calibration distributions).
- Persist provenance in a traceable, SQLite/Postgres-compatible way.
- Never invent source data. If a source is unavailable, document it and skip.

Usage
-----
  python scripts/generate_calibrated_dataset.py --dry-run
  python scripts/generate_calibrated_dataset.py --write-db --db sqlite:///data/enruta.db
  python scripts/generate_calibrated_dataset.py --output data/generated

This is a starter implementation; see docs/DATASET_CALIBRADO.md.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sqlite3
import sys
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# ---------------------------------------------------------------------------
# Verified calibration constants (DO NOT invent values; update from source)
# ---------------------------------------------------------------------------

# Source: MITMA Observatorio de Costes del Transporte de Mercancías por Carretera,
# Julio 2024 (PDF oficial).
# URL: https://cdn.transportes.gob.es/portal-web-transportes/transporte-terrestre/actividades-servicios/observatorios-costes-transporte-mercancias/2024/observatorio_costes_mercancias_2024-07_julio.pdf
# Retrieved/parsed: 2026-11-27 with pdfplumber from official PDF.
MITMA_COSTES_2024_07 = {
    "source_key": "mitma_costes_2024_07",
    "source_name": "MITMA Observatorio de Costes del Transporte de Mercancías por Carretera",
    "source_url": (
        "https://cdn.transportes.gob.es/portal-web-transportes/transporte-terrestre/"
        "actividades-servicios/observatorios-costes-transporte-mercancias/2024/"
        "observatorio_costes_mercancias_2024-07_julio.pdf"
    ),
    "source_type": "calibration",
    "license": "Datos públicos AGESP/MITMA; verificar condiciones de reutilización y atribución.",
    "retrieved_at": "2026-11-27",
    "vehicle_profiles": {
        # Values from section 2.x "COSTES UNITARIOS TOTAL EN CARGA" of the July 2024 PDF.
        "articulado_carga_general": {
            "eur_km_total": 1.3031,
            "eur_km_loaded": 1.5330,
            "eur_h_total": 86.87,
            "eur_h_loaded": 102.20,
            "km_year": 120000,
            "h_year": 1800,
            "loaded_pct": 0.85,
            "payload_kg": 25000,
        },
        "articulado_carga_general_internacional": {
            "eur_km_total": 1.4816,
            "eur_km_loaded": 1.6462,
            "eur_h_total": 111.12,
            "eur_h_loaded": 123.47,
            "km_year": 150000,
            "h_year": 2000,
            "loaded_pct": 0.90,
            "payload_kg": 25000,
        },
        "tren_carretera": {
            "eur_km_total": 1.2823,
            "eur_km_loaded": 1.5086,
            "eur_h_total": 85.49,
            "eur_h_loaded": 100.57,
            "km_year": 120000,
            "h_year": 1800,
            "loaded_pct": 0.85,
            "payload_kg": 24000,  # TODO: confirm exact payload from PDF table
        },
        "rigido_3ejes_carga_general": {
            "eur_km_total": 1.2040,
            "eur_km_loaded": 1.4165,
            "eur_h_total": 63.54,
            "eur_h_loaded": 74.76,
            "km_year": 95000,
            "h_year": 1800,
            "loaded_pct": 0.85,
            "payload_kg": 16000,  # TODO: confirm exact payload from PDF table
        },
        "rigido_2ejes_carga_general": {
            "eur_km_total": 1.1137,
            "eur_km_loaded": 1.3921,
            "eur_h_total": 55.68,
            "eur_h_loaded": 69.60,
            "km_year": 90000,
            "h_year": 1800,
            "loaded_pct": 0.80,
            "payload_kg": 9000,  # TODO: confirm exact payload from PDF table
        },
        "rigido_2ejes_distribucion": {
            "eur_km_total": 1.1102,
            "eur_km_loaded": 1.4803,
            "eur_h_total": 43.18,
            "eur_h_loaded": 57.57,
            "km_year": 70000,
            "h_year": 1800,
            "loaded_pct": 0.75,
            "payload_kg": 4500,  # TODO: confirm exact payload from PDF table
        },
        "furgoneta": {
            "eur_km_total": 1.1400,
            "eur_km_loaded": 1.5201,
            "eur_h_total": 31.67,
            "eur_h_loaded": 42.22,
            "km_year": 50000,
            "h_year": 1800,
            "loaded_pct": 0.75,
            "payload_kg": 1500,  # TODO: confirm exact payload from PDF table
        },
        "frigorifico_articulado": {
            "eur_km_total": 1.4112,
            "eur_km_loaded": 1.7640,
            "eur_h_total": 94.08,
            "eur_h_loaded": 117.60,
            "km_year": 120000,
            "h_year": 1800,
            "loaded_pct": 0.80,
            "payload_kg": 24000,  # TODO: confirm exact payload from PDF table
        },
    },
}

# Source: OTLE Informe Anual 2025, Tabla 17 - Principales flujos interregionales
# bidireccionales de transporte de mercancías por carretera (toneladas), 2024.
# URL: https://otle.transportes.gob.es/informes-anuales-monograficos/informes-anuales/informe-anual-otle-2025/2/2/6
# Retrieved: 2026-11-27 via webfetch. Coverage: top 10 bidirectional flows only.
OTLE_OD_TOP10_2024 = {
    "source_key": "otle_eptmc_interregional_2024_top10",
    "source_name": "OTLE/EPTMC Principales flujos interregionales carretera 2024 (top 10)",
    "source_url": (
        "https://otle.transportes.gob.es/informes-anuales-monograficos/informes-anuales/"
        "informe-anual-otle-2025/2/2/6"
    ),
    "source_type": "calibration",
    "license": "© OTLE/MITMA; consultar aviso legal OTLE.",
    "retrieved_at": "2026-11-27",
    "coverage": "top10_bidirectional_only",
    "flows": [
        {"origin_ccaa": "Castilla-La Mancha", "dest_ccaa": "Comunidad de Madrid", "tonnes_2024": 38282, "share_interregional": 0.096},
        {"origin_ccaa": "Aragón", "dest_ccaa": "Cataluña", "tonnes_2024": 25344, "share_interregional": 0.064},
        {"origin_ccaa": "Comunidad Valenciana", "dest_ccaa": "Región de Murcia", "tonnes_2024": 19297, "share_interregional": 0.049},
        {"origin_ccaa": "Cataluña", "dest_ccaa": "Comunidad Valenciana", "tonnes_2024": 16889, "share_interregional": 0.042},
        {"origin_ccaa": "Castilla-La Mancha", "dest_ccaa": "Comunidad Valenciana", "tonnes_2024": 15986, "share_interregional": 0.040},
        {"origin_ccaa": "Aragón", "dest_ccaa": "Comunidad Valenciana", "tonnes_2024": 12028, "share_interregional": 0.030},
        {"origin_ccaa": "Castilla y León", "dest_ccaa": "Comunidad de Madrid", "tonnes_2024": 11111, "share_interregional": 0.028},
        {"origin_ccaa": "Andalucía", "dest_ccaa": "Comunidad Valenciana", "tonnes_2024": 10589, "share_interregional": 0.027},
        {"origin_ccaa": "Andalucía", "dest_ccaa": "Castilla-La Mancha", "tonnes_2024": 10060, "share_interregional": 0.025},
        {"origin_ccaa": "Andalucía", "dest_ccaa": "Región de Murcia", "tonnes_2024": 9691, "share_interregional": 0.024},
    ],
    # TODO: Replace with full CCAA O-D matrix from BDOTLE dataset 282 when downloaded.
    # https://otle.transportes.gob.es/datos-graficos-mapas/datos-anuales/movilidad/demanda/carretera/mercancias/flujos-transporte/282
}

# Source: MAPA - Bodegas e Industrias Agroalimentarias pertenecientes a DOP o IGP.
# URL: https://mapa.gob.es/en/cartografia-y-sig/ide/descargas/alimentacion/bodegas-industrias-agroalimentarias
# License: "uso libre y gratuito... atribución obligatoria: © Ministerio de Agricultura, Pesca y Alimentación (MAPA)"
# Retrieved page: 2026-11-27. Programmatic zip download returned HTML in this session; manual download required.
MAPA_DOPIGP_BODEGAS = {
    "source_key": "mapa_dopigp_bodegas_industrias",
    "source_name": "MAPA Bodegas e Industrias Agroalimentarias DOP/IGP",
    "source_url": "https://mapa.gob.es/en/cartografia-y-sig/ide/descargas/alimentacion/bodegas-industrias-agroalimentarias",
    "download_url": "https://www.mapa.gob.es/app/descargas/descargafichero.aspx?f=bodegas-industrias-agroalimentarias.zip",
    "source_type": "real_node",
    "license": "Uso libre y gratuito con atribución MAPA; no comercial/venta ni vinculación salud.",
    "retrieved_at": None,  # set when manually downloaded
    "expected_local_path": "data/raw/mapa/bodegas-industrias-agroalimentarias.zip",
    "notes": "Manual download required. Verify shapefile fields after download.",
}

DATA_SOURCES = [MITMA_COSTES_2024_07, OTLE_OD_TOP10_2024, MAPA_DOPIGP_BODEGAS]


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class DataSource:
    source_key: str
    source_name: str
    source_url: str
    source_type: str  # real_node | calibration | mixed
    license: str = ""
    retrieved_at: str | None = None
    checksum_sha256: str = ""
    notes: str = ""
    metadata_json: dict[str, Any] = field(default_factory=dict)


@dataclass
class ProvenanceRecord:
    entity_type: str
    entity_id: int | str
    procedencia_tipo: str  # real_node | calibrated_synthetic | simulado | ...
    source_key: str | None = None
    source_record_id: str = ""
    source_url: str = ""
    retrieved_at: str | None = None
    calibration_ref: str = ""
    calibration_params: dict[str, Any] = field(default_factory=dict)
    confidence: float | None = None
    notes: str = ""


@dataclass
class RealNode:
    nombre: str
    tipo: str
    localidad: str
    provincia_id: int
    lat: float
    lon: float
    source_key: str
    source_record_id: str
    source_url: str
    retrieved_at: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Schema helpers (SQLite/Postgres compatible DDL as strings)
# ---------------------------------------------------------------------------

SCHEMA_PROVENANCE_SQLITE = """
CREATE TABLE IF NOT EXISTS data_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT NOT NULL UNIQUE,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_type TEXT NOT NULL,
    license TEXT DEFAULT '',
    retrieved_at TEXT,
    checksum_sha256 TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    metadata_json TEXT DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS entity_provenance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    procedencia_tipo TEXT NOT NULL,
    source_id INTEGER,
    source_record_id TEXT DEFAULT '',
    source_url TEXT DEFAULT '',
    retrieved_at TEXT,
    calibration_ref TEXT DEFAULT '',
    calibration_params_json TEXT DEFAULT '{}',
    confidence REAL,
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_entity_provenance_entity ON entity_provenance(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_entity_provenance_source ON entity_provenance(source_id);
"""

# For Postgres, replace AUTOINCREMENT->SERIAL, datetime('now')->CURRENT_TIMESTAMP.
SCHEMA_PROVENANCE_POSTGRES = """
CREATE TABLE IF NOT EXISTS data_sources (
    id SERIAL PRIMARY KEY,
    source_key TEXT NOT NULL UNIQUE,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_type TEXT NOT NULL,
    license TEXT DEFAULT '',
    retrieved_at TEXT,
    checksum_sha256 TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    metadata_json TEXT DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS entity_provenance (
    id SERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    procedencia_tipo TEXT NOT NULL,
    source_id INTEGER,
    source_record_id TEXT DEFAULT '',
    source_url TEXT DEFAULT '',
    retrieved_at TEXT,
    calibration_ref TEXT DEFAULT '',
    calibration_params_json TEXT DEFAULT '{}',
    confidence REAL,
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_entity_provenance_entity ON entity_provenance(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_entity_provenance_source ON entity_provenance(source_id);
"""

ENTITY_TABLES = ["productores", "transportistas", "ofertas", "demandas", "matches"]

PROVENANCE_COLUMNS_SQLITE = [
    "ALTER TABLE {table} ADD COLUMN procedencia_tipo TEXT DEFAULT 'simulado'",
    "ALTER TABLE {table} ADD COLUMN source_id INTEGER",
    "ALTER TABLE {table} ADD COLUMN source_record_id TEXT DEFAULT ''",
    "ALTER TABLE {table} ADD COLUMN calibration_ref TEXT DEFAULT ''",
]

PROVENANCE_COLUMNS_POSTGRES = [
    "ALTER TABLE {table} ADD COLUMN IF NOT EXISTS procedencia_tipo TEXT DEFAULT 'simulado'",
    "ALTER TABLE {table} ADD COLUMN IF NOT EXISTS source_id INTEGER",
    "ALTER TABLE {table} ADD COLUMN IF NOT EXISTS source_record_id TEXT DEFAULT ''",
    "ALTER TABLE {table} ADD COLUMN IF NOT EXISTS calibration_ref TEXT DEFAULT ''",
]


def ensure_provenance_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_PROVENANCE_SQLITE)
    for table in ENTITY_TABLES:
        existing = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        for tpl in PROVENANCE_COLUMNS_SQLITE:
            col = tpl.split(" ADD COLUMN ")[1].split(" ")[0]
            if col not in existing:
                try:
                    conn.execute(tpl.format(table=table))
                except sqlite3.OperationalError:
                    pass  # table may not exist in dry-run/minimal DB
    conn.commit()


# ---------------------------------------------------------------------------
# Source registry
# ---------------------------------------------------------------------------


def upsert_data_source(conn: sqlite3.Connection, src: dict[str, Any]) -> int:
    conn.execute(
        """
        INSERT INTO data_sources (source_key, source_name, source_url, source_type, license, retrieved_at, checksum_sha256, notes, metadata_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(source_key) DO UPDATE SET
            source_name=excluded.source_name,
            source_url=excluded.source_url,
            source_type=excluded.source_type,
            license=excluded.license,
            retrieved_at=COALESCE(excluded.retrieved_at, data_sources.retrieved_at),
            checksum_sha256=CASE WHEN excluded.checksum_sha256 != '' THEN excluded.checksum_sha256 ELSE data_sources.checksum_sha256 END,
            notes=excluded.notes,
            metadata_json=excluded.metadata_json
        """,
        (
            src["source_key"],
            src["source_name"],
            src["source_url"],
            src["source_type"],
            src.get("license", ""),
            src.get("retrieved_at"),
            src.get("checksum_sha256", ""),
            src.get("notes", ""),
            json.dumps(src.get("metadata_json", {}), ensure_ascii=False),
        ),
    )
    row = conn.execute("SELECT id FROM data_sources WHERE source_key = ?", (src["source_key"],)).fetchone()
    return int(row[0])


def insert_provenance(conn: sqlite3.Connection, prov: ProvenanceRecord, source_id: int | None) -> None:
    conn.execute(
        """
        INSERT INTO entity_provenance
        (entity_type, entity_id, procedencia_tipo, source_id, source_record_id, source_url, retrieved_at,
         calibration_ref, calibration_params_json, confidence, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            prov.entity_type,
            int(prov.entity_id),
            prov.procedencia_tipo,
            source_id,
            prov.source_record_id,
            prov.source_url,
            prov.retrieved_at,
            prov.calibration_ref,
            json.dumps(prov.calibration_params, ensure_ascii=False),
            prov.confidence,
            prov.notes,
        ),
    )


# ---------------------------------------------------------------------------
# Real node ingestion
# ---------------------------------------------------------------------------


def load_mapa_dopigp_nodes(raw_path: Path) -> list[RealNode]:
    """Load MAPA DOP/IGP bodegas/industrias shapefile if present locally.

    TODO: Confirm actual field names after manual download. The shapefile schema
    is not verified in this session because programmatic download returned HTML.
    """
    if not raw_path.exists():
        print(f"[skip] MAPA DOP/IGP not found at {raw_path}")
        print("       Manual download: " + MAPA_DOPIGP_BODEGAS["download_url"])
        return []

    try:
        import geopandas as gpd  # optional dependency
    except Exception as exc:
        print(f"[skip] geopandas unavailable ({exc}); cannot read shapefile")
        return []

    # Accept zip or shp
    read_path = raw_path
    if raw_path.suffix.lower() == ".zip":
        read_path = f"zip://{raw_path.resolve()}"

    gdf = gpd.read_file(read_path)
    if gdf.crs and gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(epsg=4326)

    # TODO: Map real field names. These are guesses; inspect gdf.columns after download.
    name_cols = [c for c in gdf.columns if c.lower() in {"nombre", "name", "razon", "razonsocial", "denominaci"}]
    prov_cols = [c for c in gdf.columns if "prov" in c.lower()]
    muni_cols = [c for c in gdf.columns if "muni" in c.lower() or "local" in c.lower()]
    id_cols = [c for c in gdf.columns if c.lower() in {"id", "fid", "objectid", "codigo"}]

    nodes: list[RealNode] = []
    for idx, row in gdf.iterrows():
        geom = row.geometry
        if geom is None or geom.is_empty:
            continue
        lat, lon = float(geom.y), float(geom.x)
        nombre = str(row[name_cols[0]]) if name_cols else f"MAPA_DOPIGP_{idx}"
        localidad = str(row[muni_cols[0]]) if muni_cols else ""
        provincia_raw = str(row[prov_cols[0]]) if prov_cols else ""
        source_record_id = str(row[id_cols[0]]) if id_cols else str(idx)
        provincia_id = map_provincia_to_id(provincia_raw)
        nodes.append(
            RealNode(
                nombre=nombre,
                tipo="bodega_industria_dopigp",
                localidad=localidad,
                provincia_id=provincia_id,
                lat=lat,
                lon=lon,
                source_key=MAPA_DOPIGP_BODEGAS["source_key"],
                source_record_id=source_record_id,
                source_url=MAPA_DOPIGP_BODEGAS["source_url"],
                retrieved_at=MAPA_DOPIGP_BODEGAS.get("retrieved_at"),
                raw={k: (None if str(v) == "nan" else v) for k, v in row.drop(labels="geometry", errors="ignore").to_dict().items()},
            )
        )
    print(f"[ok] MAPA DOP/IGP nodes loaded: {len(nodes)}")
    return nodes


# Minimal province name->id mapping; extend with src.ingestors.provincias if needed.
_PROV_NAME_TO_ID = {
    "alava": 1, "álava": 1, "araba": 1, "albacete": 2, "alicante": 3, "almeria": 4, "almería": 4,
    "avila": 5, "ávila": 5, "badajoz": 6, "illes balears": 7, "islas baleares": 7, "baleares": 7,
    "barcelona": 8, "burgos": 9, "caceres": 10, "cáceres": 10, "cadiz": 11, "cádiz": 11,
    "castellon": 12, "castellón": 12, "ciudad real": 13, "cordoba": 14, "córdoba": 14,
    "a coruna": 15, "a coruña": 15, "la coruna": 15, "cuenca": 16, "girona": 17, "granada": 18,
    "guadalajara": 19, "gipuzkoa": 20, "guipuzcoa": 20, "huelva": 21, "huesca": 22, "jaen": 23,
    "jaén": 23, "leon": 24, "león": 24, "lleida": 25, "la rioja": 26, "lugo": 27, "madrid": 28,
    "malaga": 29, "málaga": 29, "murcia": 30, "navarra": 31, "ourense": 32, "asturias": 33,
    "palencia": 34, "las palmas": 35, "pontevedra": 36, "salamanca": 37, "santa cruz de tenerife": 38,
    "cantabria": 39, "segovia": 40, "sevilla": 41, "soria": 42, "tarragona": 43, "teruel": 44,
    "toledo": 45, "valencia": 46, "valladolid": 47, "bizkaia": 48, "vizcaya": 48, "zamora": 49,
    "zaragoza": 50, "ceuta": 51, "melilla": 52,
}


def map_provincia_to_id(name: Any) -> int:
    if name is None:
        return 0
    key = str(name).strip().lower()
    if key.isdigit():
        return int(key)
    return _PROV_NAME_TO_ID.get(key, 0)


# ---------------------------------------------------------------------------
# Calibrated synthetic generation
# ---------------------------------------------------------------------------


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    from math import asin, cos, radians, sin, sqrt

    r = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * r * asin(sqrt(a))


def build_od_sampler(rng: random.Random) -> list[dict[str, Any]]:
    flows = OTLE_OD_TOP10_2024["flows"]
    # Expand bidirectionally; shares are from top10 only, so normalize over expanded set.
    expanded = []
    for f in flows:
        expanded.append({**f, "origin": f["origin_ccaa"], "dest": f["dest_ccaa"]})
        expanded.append({**f, "origin": f["dest_ccaa"], "dest": f["origin_ccaa"]})
    total = sum(f["share_interregional"] for f in expanded)
    for f in expanded:
        f["weight"] = f["share_interregional"] / total
    return expanded


def sample_od(expanded: list[dict[str, Any]], rng: random.Random) -> dict[str, Any]:
    x = rng.random()
    acc = 0.0
    for f in expanded:
        acc += f["weight"]
        if x <= acc:
            return f
    return expanded[-1]


def generate_calibrated_synthetic(
    real_nodes: list[RealNode],
    *,
    n_ofertas: int = 200,
    n_demandas: int = 200,
    seed: int = 20261127,
) -> dict[str, list[dict[str, Any]]]:
    """Generate calibrated synthetic ofertas/demandas anchored to real nodes.

    Calibration sources:
    - MITMA costes 2024-07 for vehicle/cost parameters.
    - OTLE EPTMC top10 2024 for O-D priors (partial coverage; TODO full matrix).

    No fabricated source data: random generation is explicitly synthetic but its
    parameters/distributions are anchored to cited calibration sources.
    """
    rng = random.Random(seed)
    od = build_od_sampler(rng)
    vehicle_profiles = list(MITMA_COSTES_2024_07["vehicle_profiles"].items())

    if not real_nodes:
        print("[warn] No real nodes available; synthetic records will be anchored to fallback municipal coords.")
        print("       TODO: provide MAPA DOP/IGP or other real_node source in data/raw/.")

    # Fallback anchor points from existing municipalities if no real nodes.
    anchors: list[dict[str, Any]] = []
    for n in real_nodes:
        anchors.append({"nombre": n.nombre, "lat": n.lat, "lon": n.lon, "provincia_id": n.provincia_id, "localidad": n.localidad})
    if not anchors:
        try:
            from src.ingestors.municipios_data import get_municipios  # type: ignore

            for mid, nombre, provincia_id, lat, lon, _pop in get_municipios():
                anchors.append({"nombre": nombre, "lat": lat, "lon": lon, "provincia_id": provincia_id, "localidad": nombre, "municipio_id": mid})
        except Exception as exc:
            print(f"[warn] Could not load fallback municipios: {exc}")

    if not anchors:
        raise RuntimeError("No anchors available for generation")

    # Map CCAA names to province IDs roughly via provincias list.
    ccaa_to_prov_ids: dict[str, list[int]] = {}
    try:
        from src.ingestors.provincias import PROVINCIAS  # type: ignore

        for pid, _pname, _code, ccaa in PROVINCIAS:
            ccaa_to_prov_ids.setdefault(ccaa, []).append(pid)
    except Exception:
        pass

    def pick_anchor_for_ccaa(ccaa: str) -> dict[str, Any]:
        prov_ids = set(ccaa_to_prov_ids.get(ccaa, []))
        candidates = [a for a in anchors if a.get("provincia_id") in prov_ids] if prov_ids else []
        if not candidates:
            candidates = anchors
        return rng.choice(candidates)

    ofertas = []
    demandas = []
    now = datetime.now(UTC).isoformat()

    for i in range(1, n_ofertas + 1):
        flow = sample_od(od, rng)
        origin = pick_anchor_for_ccaa(flow["origin"])
        dest = pick_anchor_for_ccaa(flow["dest"])
        vname, vprof = rng.choice(vehicle_profiles)
        cap = float(vprof["payload_kg"])
        available = round(cap * rng.uniform(0.15, 0.85), 2)
        km = haversine_km(origin["lat"], origin["lon"], dest["lat"], dest["lon"]) * 1.3
        # Calibrated cost model: MITMA €/km_loaded as reference, with margin.
        # TODO: calibrate margin_factor with MITMA Observatorio de Precios.
        margin_factor = 1.15
        precio = round(km * float(vprof["eur_km_loaded"]) * (available / max(cap, 1)) * margin_factor, 2)
        ofertas.append(
            {
                "id": i,
                "transportista_id": rng.randint(1, 500),  # TODO: link to real transportista nodes
                "origen_localidad": origin["localidad"],
                "origen_lat": round(origin["lat"] + rng.uniform(-0.01, 0.01), 6),
                "origen_lon": round(origin["lon"] + rng.uniform(-0.01, 0.01), 6),
                "destino_localidad": dest["localidad"],
                "destino_lat": round(dest["lat"] + rng.uniform(-0.01, 0.01), 6),
                "destino_lon": round(dest["lon"] + rng.uniform(-0.01, 0.01), 6),
                "fecha": f"2026-{rng.randint(1,12):02d}-{rng.randint(1,28):02d}",
                "capacidad_disponible_kg": available,
                "precio_sugerido": precio,
                "activa": 1,
                "procedencia_tipo": "calibrated_synthetic",
                "calibration_ref": f"mitma_costes_2024_07:{vname};otle_eptmc_interregional_2024_top10",
                "_provenance": {
                    "procedencia_tipo": "calibrated_synthetic",
                    "calibration_ref": f"mitma_costes_2024_07:{vname};otle_eptmc_interregional_2024_top10",
                    "calibration_params": {
                        "seed": seed,
                        "vehicle_profile": vname,
                        "eur_km_loaded": vprof["eur_km_loaded"],
                        "margin_factor": margin_factor,
                        "od_flow": flow["origin"] + "->" + flow["dest"],
                        "od_source": OTLE_OD_TOP10_2024["source_url"],
                        "cost_source": MITMA_COSTES_2024_07["source_url"],
                    },
                    "retrieved_at": now,
                },
            }
        )

    productos = ["Aceite de oliva", "Vino", "Frutas y hortalizas", "Cítricos", "Cereales", "Lácteos", "Carne refrigerada"]
    for i in range(1, n_demandas + 1):
        flow = sample_od(od, rng)
        origin = pick_anchor_for_ccaa(flow["origin"])
        dest = pick_anchor_for_ccaa(flow["dest"])
        kg = float(rng.choice([100, 250, 500, 1000, 2000, 5000, 10000]))
        demandas.append(
            {
                "id": i,
                "productor_id": rng.randint(1, 500),  # TODO: link to real productor nodes
                "origen_localidad": origin["localidad"],
                "origen_lat": round(origin["lat"] + rng.uniform(-0.01, 0.01), 6),
                "origen_lon": round(origin["lon"] + rng.uniform(-0.01, 0.01), 6),
                "destino_localidad": dest["localidad"],
                "destino_lat": round(dest["lat"] + rng.uniform(-0.01, 0.01), 6),
                "destino_lon": round(dest["lon"] + rng.uniform(-0.01, 0.01), 6),
                "kg": kg,
                "producto": rng.choice(productos),
                "urgente": 1 if rng.random() < 0.15 else 0,
                "activa": 1,
                "procedencia_tipo": "calibrated_synthetic",
                "calibration_ref": "otle_eptmc_interregional_2024_top10",
                "_provenance": {
                    "procedencia_tipo": "calibrated_synthetic",
                    "calibration_ref": "otle_eptmc_interregional_2024_top10",
                    "calibration_params": {
                        "seed": seed,
                        "kg": kg,
                        "od_flow": flow["origin"] + "->" + flow["dest"],
                        "od_source": OTLE_OD_TOP10_2024["source_url"],
                    },
                    "retrieved_at": now,
                },
            }
        )

    return {"ofertas": ofertas, "demandas": demandas}


# ---------------------------------------------------------------------------
# Manifest / export
# ---------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(output_dir: Path, manifest: dict[str, Any]) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "dataset_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    cols: list[str] = []
    seen: set[str] = set()
    for r in rows:
        for k in r.keys():
            if k not in seen and not k.startswith("_"):
                seen.add(k)
                cols.append(k)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in cols})


# ---------------------------------------------------------------------------
# DB write (optional)
# ---------------------------------------------------------------------------


def write_to_sqlite(db_path: Path, generated: dict[str, list[dict[str, Any]]], real_nodes: list[RealNode]) -> None:
    conn = sqlite3.connect(db_path)
    try:
        ensure_provenance_schema(conn)
        source_ids: dict[str, int] = {}
        for src in DATA_SOURCES:
            meta = {k: v for k, v in src.items() if k not in {"source_key", "source_name", "source_url", "source_type", "license", "retrieved_at", "checksum_sha256", "notes"}}
            source_ids[src["source_key"]] = upsert_data_source(conn, {**src, "metadata_json": meta})

        # Insert real nodes as productores (starter mapping; adjust to domain model).
        for _i, n in enumerate(real_nodes, start=1):
            # TODO: use proper upsert keyed by (source_key, source_record_id) to avoid duplicates.
            conn.execute(
                """
                INSERT INTO productores (nombre, tipo, localidad, provincia_id, lat, lon, procedencia_tipo, source_id, source_record_id, calibration_ref)
                VALUES (?, ?, ?, ?, ?, ?, 'real_node', ?, ?, '')
                """,
                (n.nombre, n.tipo, n.localidad, n.provincia_id, n.lat, n.lon, source_ids.get(n.source_key), n.source_record_id),
            )
            entity_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            insert_provenance(
                conn,
                ProvenanceRecord(
                    entity_type="productor",
                    entity_id=entity_id,
                    procedencia_tipo="real_node",
                    source_key=n.source_key,
                    source_record_id=n.source_record_id,
                    source_url=n.source_url,
                    retrieved_at=n.retrieved_at,
                    notes="Imported from MAPA DOP/IGP; verify field mapping.",
                ),
                source_ids.get(n.source_key),
            )

        # Insert calibrated synthetic ofertas/demandas.
        for oferta in generated["ofertas"]:
            prov = oferta.pop("_provenance", {})
            conn.execute(
                """
                INSERT INTO ofertas (transportista_id, origen_localidad, origen_lat, origen_lon, destino_localidad, destino_lat, destino_lon,
                                     fecha, capacidad_disponible_kg, precio_sugerido, activa, procedencia_tipo, source_id, source_record_id, calibration_ref)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    oferta["transportista_id"], oferta["origen_localidad"], oferta["origen_lat"], oferta["origen_lon"],
                    oferta["destino_localidad"], oferta["destino_lat"], oferta["destino_lon"],
                    oferta["fecha"], oferta["capacidad_disponible_kg"], oferta["precio_sugerido"], oferta["activa"],
                    oferta["procedencia_tipo"], None, "", oferta["calibration_ref"],
                ),
            )
            entity_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            insert_provenance(
                conn,
                ProvenanceRecord(
                    entity_type="oferta",
                    entity_id=entity_id,
                    procedencia_tipo="calibrated_synthetic",
                    calibration_ref=prov.get("calibration_ref", oferta["calibration_ref"]),
                    calibration_params=prov.get("calibration_params", {}),
                    retrieved_at=prov.get("retrieved_at"),
                    notes="Calibrated synthetic offer; not a real transport offer.",
                ),
                None,
            )

        for demanda in generated["demandas"]:
            prov = demanda.pop("_provenance", {})
            conn.execute(
                """
                INSERT INTO demandas (productor_id, origen_localidad, origen_lat, origen_lon, destino_localidad, destino_lat, destino_lon,
                                      kg, producto, urgente, activa, procedencia_tipo, source_id, source_record_id, calibration_ref)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    demanda["productor_id"], demanda["origen_localidad"], demanda["origen_lat"], demanda["origen_lon"],
                    demanda["destino_localidad"], demanda["destino_lat"], demanda["destino_lon"],
                    demanda["kg"], demanda["producto"], demanda["urgente"], demanda["activa"],
                    demanda["procedencia_tipo"], None, "", demanda["calibration_ref"],
                ),
            )
            entity_id = int(conn.execute("SELECT last_insert_rowid()").fetchone()[0])
            insert_provenance(
                conn,
                ProvenanceRecord(
                    entity_type="demanda",
                    entity_id=entity_id,
                    procedencia_tipo="calibrated_synthetic",
                    calibration_ref=prov.get("calibration_ref", demanda["calibration_ref"]),
                    calibration_params=prov.get("calibration_params", {}),
                    retrieved_at=prov.get("retrieved_at"),
                    notes="Calibrated synthetic demand; not a real shipment request.",
                ),
                None,
            )

        conn.commit()
        print(f"[ok] Wrote calibrated dataset to {db_path}")
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate calibrated EnRuta dataset with provenance.")
    p.add_argument("--dry-run", action="store_true", help="Do not write DB; export manifest/CSVs only (default behavior).")
    p.add_argument("--write-db", action="store_true", help="Write to SQLite DB (requires schema/provenance migration applied or bootstrap).")
    p.add_argument("--db", default=str(ROOT / "data" / "enruta.db"), help="SQLite DB path for --write-db.")
    p.add_argument("--output", default=str(ROOT / "data" / "generated"), help="Output directory for manifest/CSVs.")
    p.add_argument("--mapa-path", default=str(ROOT / "data" / "raw" / "mapa" / "bodegas-industrias-agroalimentarias.zip"), help="Local MAPA DOP/IGP shapefile/zip path.")
    p.add_argument("--n-ofertas", type=int, default=200)
    p.add_argument("--n-demandas", type=int, default=200)
    p.add_argument("--seed", type=int, default=20261127)
    return p.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("== EnRuta calibrated dataset generator ==")
    print(f"seed={args.seed} n_ofertas={args.n_ofertas} n_demandas={args.n_demandas}")
    print("Sources (declared):")
    for s in DATA_SOURCES:
        print(f" - {s['source_key']}: {s['source_url']}")

    real_nodes = load_mapa_dopigp_nodes(Path(args.mapa_path))
    generated = generate_calibrated_synthetic(
        real_nodes,
        n_ofertas=args.n_ofertas,
        n_demandas=args.n_demandas,
        seed=args.seed,
    )

    # Export CSVs (without internal _provenance)
    write_csv(output_dir / "real_nodes.csv", [asdict(n) for n in real_nodes])
    write_csv(output_dir / "ofertas_calibrated.csv", generated["ofertas"])
    write_csv(output_dir / "demandas_calibrated.csv", generated["demandas"])

    manifest = {
        "generated_at": datetime.now(UTC).isoformat(),
        "generator": "scripts/generate_calibrated_dataset.py",
        "seed": args.seed,
        "counts": {
            "real_nodes": len(real_nodes),
            "ofertas_calibrated_synthetic": len(generated["ofertas"]),
            "demandas_calibrated_synthetic": len(generated["demandas"]),
        },
        "sources": DATA_SOURCES,
        "notes": [
            "real_node records are only present when local MAPA source files exist.",
            "calibrated_synthetic records use MITMA/OTLE calibration parameters; they are not real shipments.",
            "OTLE O-D calibration currently uses top 10 flows only; replace with BDOTLE dataset 282 for full matrix.",
            "MAPA DOP/IGP programmatic download may require manual browser download.",
        ],
        "todos": [
            "Download BDOTLE dataset 282 (CCAA O-D full matrix) and implement loader.",
            "Manually download MAPA DOP/IGP shapefile and verify field mapping.",
            "Add Alembic migration for data_sources/entity_provenance and provenance columns.",
            "Calibrate pricing margin/empty-return/CO2 factors with cited sources before production use.",
            "Add dedup by (source_key, source_record_id) for real_node ingestion.",
        ],
    }
    manifest_path = write_manifest(output_dir, manifest)
    print(f"[ok] Manifest written: {manifest_path}")

    if args.write_db:
        db_path = Path(args.db)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        write_to_sqlite(db_path, generated, real_nodes)
    else:
        print("[dry-run] DB not written. Use --write-db to persist.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
