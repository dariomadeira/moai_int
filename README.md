# Moai Internacional — plugin .dex (Contrato moai v1)

Plugin del motor **moai3** que expone los canales en vivo del repositorio
[`Romaxa55/world_ip_tv`](https://github.com/Romaxa55/world_ip_tv): una
agregación de ~14.000 entradas de 515 playlists públicas (en su mayoría de
[iptv-org](https://github.com/iptv-org/iptv)), actualizada a diario.

El catálogo de este plugin **no** es el listado crudo: cada stream se probó
de verdad antes de entrar. Solo quedan los que respondieron 2xx y entregaron
una playlist HLS válida (`#EXTM3U`).

- **Tag:** `Intl`
- **ID:** `moai_int`
- **Versión:** `1.0.0`
- **Clase:** `com.infomak.moai.intl.MoaiIntPlugin`
- **Canales:** **6.534** en **175 países/territorios** (2026-12-02).
- **Fuente:** `https://github.com/Romaxa55/world_ip_tv` (`output/index.m3u`).
- **Resolución:** directa (sin proxy ni servidor intermediario). Cada canal
  resuelve a su URL HLS pública con un `User-Agent` de navegador.

## Cómo funciona

1. `manifest.json` lista los canales (id, nombre, logo, categoría, país y
   bandera). Es lo que lee moai3 al instalar el plugin.
2. Al elegir un canal, moai3 llama `resolve(channelId)` en el `.dex`.
3. `MoaiIntPlugin` busca la URL en `MoaiIntCatalog` y devuelve
   `ResolveResult(url, headers, null, "hls", 0)`.
4. ExoPlayer reproduce el HLS. El `User-Agent` se aplica a toda la cadena
   (master, variantes y segmentos) por el host.

No hay DRM ni tokens: son señales HLS públicas.

## Instalación en moai3

Desde **Fuentes / Plugins**, ingresar cualquiera de estas URLs HTTPS
(ajustar `usuario/repo` si el plugin se publica en otro lado):

- `https://raw.githubusercontent.com/dariomadeira/moaiplug_int/main/manifest.json`
- `https://raw.githubusercontent.com/dariomadeira/moaiplug_int/main/plugin.dex`

El host deriva la otra URL automáticamente. También sirve la URL de
`plugin.dex`.

## Cobertura del catálogo

| Métrica | Valor |
|---|---|
| Entradas en `world_ip_tv` | 14.001 |
| URLs únicas | 7.519 |
| Streams válidos al validar | 6.582 |
| Canales finales (deduplicados) | 6.534 |
| Países/territorios | 175 |
| Categorías | 11 |

Categorías: General, Noticias, Cine y Series, Radios, Deportes, Música,
Infantil, Variedades, Documentales, Religión y Cultura.

La validación se hizo desde Argentina el 2026-12-02. Por eso:

- Los canales geo-bloqueados para esta región no están incluidos.
- Los streams efímeros (eventos deportivos, feeds temporales) pueden dejar
  de andar después; volver a correr la validación los limpia.
- Se excluyeron 3 canales de contenido para adultos.

## Regenerar el catálogo

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File scripts\refresh.ps1
```

```bash
# Linux/macOS
python3 scripts/validate_streams.py   # requiere data/index.m3u descargado
python3 scripts/build_catalog.py
./build.sh
```

`refresh.ps1` hace todo: descarga `index.m3u`, `playlists.txt`,
`countries.json` y los nombres de países en español; valida los streams en
paralelo; genera `manifest.json` + `MoaiIntCatalog.java`; y compila
`plugin.dex` actualizando el `sha256`.

Para validar solamente un archivo existente:

```powershell
py -3 scripts\validate_streams.py data\index.m3u data\working.jsonl 150
```

## Revisar actualizaciones

Cada refresh deja reportes listos para revisar:

- `reports/update-report.md` — qué cambió (altas, bajas, URLs, calidad).
- `reports/catalogo.md` — resumen del catálogo por país y categoría.
- `reports/catalogo.csv` — listado completo de canales.
- `reports/INDICE.md` — historial de updates.
- `ACTUALIZACION.md` — guía paso a paso y checklist.

Antes de publicar, subir la versión en `VERSION` (la app solo actualiza si
la versión remota es mayor).

## Compilar el .dex

Requisitos: JDK 8+ y Android SDK (`android.jar` + `build-tools/d8`).

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

```bash
./build.sh
```

El build compila los stubs del contrato (`src/contract`), compila el plugin
(`src/plugin`), empaqueta el jar, corre `d8 --min-api 21` y actualiza el
`sha256` de `manifest.json`.

## Estructura

```
moai_int/
├── manifest.json                 catálogo que lee moai3 (6.534 canales)
├── plugin.dex                    plugin compilado
├── build.ps1 / build.sh          compilación + sha256
├── src/contract/...              espejo del contrato v1 (solo compilar)
├── src/plugin/.../MoaiIntPlugin.java
├── src/plugin/.../MoaiIntCatalog.java   catálogo generado (id, nombre, url)
├── scripts/
│   ├── validate_streams.py       valida streams en paralelo (JSONL)
│   ├── build_catalog.py          genera manifest + catálogo Java
│   ├── sample_check.py           control de playback/logos de una muestra
│   └── refresh.ps1               pipeline completo (Windows)
└── data/                         fuentes y resultados de validación (git-ignore)
```

## Notas y limitaciones

- Los logos son los `tvg-logo` del repositorio de origen; algunos pueden
  caerse con el tiempo (la app usa el logo por defecto).
- Muchos canales son feeds locales o de calidad baja (240p–576p). Se
  conservan igual: la consigna es la mayor cantidad posible de señales que
  anden.
- `world_ip_tv` solo publica URLs públicas, pero no cuenta con licencias de
  redistribución de todas las señales. Verificar el uso legal en cada país
  antes de distribuir el plugin públicamente.
- El catálogo se puede regenerar cuando se quiera; los IDs se mantienen
  estables mientras el nombre y la fuente del canal no cambien.
