param(
  [string]$BaseUrl = "http://localhost:8000"
)
$ErrorActionPreference = "Stop"
$email = "smoke+$([DateTimeOffset]::UtcNow.ToUnixTimeSeconds())@enruta.test"
$pass = "test12345"

Write-Host "== health =="
Invoke-RestMethod "$BaseUrl/health" | ConvertTo-Json -Compress

Write-Host "== ready =="
Invoke-RestMethod "$BaseUrl/ready" | ConvertTo-Json -Compress

Write-Host "== register =="
$reg = Invoke-RestMethod -Method Post "$BaseUrl/auth/register" -ContentType "application/json" -Body (@{
  email=$email; password=$pass; nombre="Smoke"; tipo="productor"; provincia_id=0; telefono=""
} | ConvertTo-Json)
$token = $reg.access_token
$headers = @{ Authorization = "Bearer $token" }

Write-Host "== me =="
Invoke-RestMethod "$BaseUrl/auth/me" -Headers $headers | ConvertTo-Json -Compress

Write-Host "== create demanda =="
Invoke-RestMethod -Method Post "$BaseUrl/demandas" -Headers $headers -ContentType "application/json" -Body (@{
  origen_localidad="Test"; origen_lat=40.4; origen_lon=-3.7; destino_localidad="Test2"; destino_lat=41.4; destino_lon=2.1; kg=100; producto="test"; urgente=0
} | ConvertTo-Json) | ConvertTo-Json -Compress

Write-Host "SMOKE OK"
