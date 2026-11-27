export type UserTipo = 'transportista' | 'productor' | 'ambos' | 'admin'

export interface User {
  id: number
  email: string
  nombre: string
  tipo: UserTipo
  telefono: string
  provincia_id: number
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: User
}

export interface Oferta {
  id: number
  transportista_id: number
  origen_localidad: string
  origen_lat: number
  origen_lon: number
  destino_localidad: string
  destino_lat: number
  destino_lon: number
  fecha: string
  capacidad_disponible_kg: number
  precio_sugerido: number
  activa: number
  ingreso_estimado_eur?: number | null
  procedencia?: string
}

export interface Demanda {
  id: number
  productor_id: number
  origen_localidad: string
  origen_lat: number
  origen_lon: number
  destino_localidad: string
  destino_lat: number
  destino_lon: number
  kg: number
  producto: string
  urgente: number
  activa: number
  coste_enruta_eur?: number | null
  coste_tradicional_eur?: number | null
  ahorro_eur?: number | null
  procedencia?: string
}

export interface Match {
  id: number
  oferta_id: number
  demanda_id: number
  ahorro_estimado: number
  co2_evitado_kg: number
  score?: number | null
  estado: string
  coste_enruta_eur?: number | null
  coste_tradicional_eur?: number | null
  ahorro_eur?: number | null
  ingreso_transportista_eur?: number | null
  procedencia?: string
}