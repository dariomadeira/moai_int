# Descarga las fuentes de world_ip_tv, valida los streams, regenera el catalogo
# y deja un reporte de diferencias contra el snapshot anterior.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

$data = Join-Path $root 'data'
New-Item -ItemType Directory -Force -Path $data | Out-Null

$catalog = Join-Path $data 'catalog.json'
$prev = Join-Path $data 'catalog.prev.json'
if (Test-Path $catalog) {
    Copy-Item $catalog $prev -Force
    Write-Host '>> Snapshot anterior guardado en data\catalog.prev.json'
}

Write-Host '>> Descargando index.m3u...'
Invoke-WebRequest -UseBasicParsing 'https://raw.githubusercontent.com/Romaxa55/world_ip_tv/master/output/index.m3u' -OutFile (Join-Path $data 'index.m3u')

Write-Host '>> Descargando playlists.txt...'
Invoke-WebRequest -UseBasicParsing 'https://raw.githubusercontent.com/Romaxa55/world_ip_tv/master/playlists.txt' -OutFile (Join-Path $data 'playlists.txt')

Write-Host '>> Descargando countries.json...'
Invoke-WebRequest -UseBasicParsing 'https://iptv-org.github.io/api/countries.json' -OutFile (Join-Path $data 'countries.json')

Write-Host '>> Descargando nombres de paises (es)...'
Invoke-WebRequest -UseBasicParsing 'https://flagcdn.com/es/codes.json' -OutFile (Join-Path $data 'flags_es.json')

Push-Location $root
try {
    Write-Host '>> Validando streams...'
    py -3 scripts\validate_streams.py data\index.m3u data\working.jsonl 150
    if ($LASTEXITCODE -ne 0) { throw "validate_streams.py fallo" }

    Write-Host '>> Generando catalogo...'
    py -3 scripts\build_catalog.py
    if ($LASTEXITCODE -ne 0) { throw "build_catalog.py fallo" }

    Write-Host '>> Generando reporte del catalogo...'
    py -3 scripts\catalog_report.py
    if ($LASTEXITCODE -ne 0) { throw "catalog_report.py fallo" }

    if (Test-Path $prev) {
        Write-Host '>> Generando reporte de diferencias...'
        py -3 scripts\diff_catalog.py $prev $catalog
        if ($LASTEXITCODE -ne 0) { throw "diff_catalog.py fallo" }
    } else {
        Write-Host '>> Primer update: no hay snapshot anterior, se omite el diff.'
    }

    Write-Host '>> Compilando plugin.dex...'
    powershell -NoProfile -ExecutionPolicy Bypass -File build.ps1
    if ($LASTEXITCODE -ne 0) { throw "build.ps1 fallo" }
} finally {
    Pop-Location
}

Write-Host 'REFRESH OK'
Write-Host 'Revisar: reports\update-report.md | reports\catalogo.md | reports\INDICE.md'
