#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://localhost:8000}"
EMAIL="${SMOKE_EMAIL:-smoke+$(date +%s)@enruta.test}"
PASS="${SMOKE_PASS:-test12345}"

echo "== health =="
curl -fsS "$BASE_URL/health" && echo

echo "== ready =="
curl -fsS "$BASE_URL/ready" && echo

echo "== register =="
REG=$(curl -fsS -X POST "$BASE_URL/auth/register" \
  -H 'Content-Type: application/json' \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\",\"nombre\":\"Smoke\",\"tipo\":\"productor\",\"provincia_id\":0,\"telefono\":\"\"}")
TOKEN=$(python -c "import json,sys; print(json.load(sys.stdin)['access_token'])" <<<"$REG")
echo "token_ok"

echo "== me =="
curl -fsS "$BASE_URL/auth/me" -H "Authorization: Bearer $TOKEN" && echo

echo "== create demanda =="
curl -fsS -X POST "$BASE_URL/demandas" \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"origen_localidad":"Test","origen_lat":40.4,"origen_lon":-3.7,"destino_localidad":"Test2","destino_lat":41.4,"destino_lon":2.1,"kg":100,"producto":"test","urgente":0}' && echo

echo "== list demandas =="
curl -fsS "$BASE_URL/demandas?limit=5" -H "Authorization: Bearer $TOKEN" && echo

echo "SMOKE OK"
