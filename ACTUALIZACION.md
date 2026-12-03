# Guía de actualización — moai_int

Este documento explica cómo refrescar el catálogo del plugin y **qué revisar**
en cada update para mantener la lista al día.

- Plugin: `moai_int` (Moai Internacional)
- Fuente: [`Romaxa55/world_ip_tv`](https://github.com/Romaxa55/world_ip_tv)
- Catálogo actual: **6.534 canales** en **175 países/territorios**
- Última actualización: **2026-12-02**

---

## 1. Actualizar en un solo comando

```powershell
powershell -ExecutionPolicy Bypass -File scripts\refresh.ps1
```

El script hace, en orden:

1. Guarda el catálogo actual en `data/catalog.prev.json` (snapshot para comparar).
2. Descarga de nuevo `index.m3u`, `playlists.txt`, `countries.json` y los
   nombres de países en español.
3. **Revalida los 7.500+ streams** en paralelo (150 hilos, ~2 minutos).
4. Regenera `manifest.json`, `data/catalog.json` y `MoaiIntCatalog.java`.
5. Genera el **reporte de diferencias** contra el snapshot anterior.
6. Genera el **reporte del catálogo** completo.
7. Compila `plugin.dex` y actualiza su `sha256` en `manifest.json`.

Si algún paso falla, el script corta y no deja un catálogo a medias.

---

## 2. Qué revisar después de actualizar

### 2.1 Resumen del update

Abrir **`reports/update-report.md`**. La primera tabla es lo importante:

| Métrica | Qué significa | Rango normal |
|---|---|---|
| Canales antes / ahora | Tamaño del catálogo | ±2% |
| Altas | Canales nuevos o que volvieron a andar | variable |
| Bajas | Canales que ya no están o no pasaron la validación | <5% |
| Cambios de URL | Mismo canal, otra URL/CDN | variable |
| Cambios de nombre/país/categoría | Correcciones de la fuente | pocos |
| Cambios de calidad | Subió/bajó la resolución declarada | pocos |
| Posibles renombrados | Misma URL, otro ID | pocos |
| Mismo nombre/país con ID nuevo | El ID cambió sin cambiar el canal | pocos |

**Checklist rápido:**

- [ ] ¿Las bajas son menos del ~5%? Si son muchas más, la fuente o la red
      fallaron: volver a correr `refresh.ps1` antes de publicar.
- [ ] ¿Hay altas/bajas masivas de un mismo país? Puede ser una playlist de
      origen que se rompió o se reorganizó. Revisar ese grupo.
- [ ] ¿Hay muchos "renombrados" o "ID nuevo"? Los favoritos viejos de la app
      pueden quedar huérfanos. Anotarlo en el changelog.
- [ ] ¿El total de canales cambió de forma razonable? (hoy: 6.534)
- [ ] ¿`plugin.dex` y `manifest.json` tienen fecha nueva?

### 2.2 Detalle de cada cambio

El mismo reporte tiene secciones con tablas y hasta 300 filas por sección:

- **Altas** — canales nuevos. Buen lugar para detectar duplicados raros.
- **Bajas** — lo que se perdió. Si un canal importante se repite como baja
  varias semanas, conviene sacarlo de la lista o buscar otra fuente.
- **Cambios de URL** — no requiere acción; el ID se mantiene.
- **Cambios de nombre/país/categoría** — revisar que la categoría siga
  teniendo sentido.
- **Cambios de calidad** — indica si el canal mejoró o empeoró.
- **Posibles renombrados / ID nuevo** — el canal es el mismo pero cambió el
  ID. Si estaba en favoritos, ese favorito puede dejar de resolver.

El detalle **completo** (sin el límite de 300 filas) está en
`reports/update-report.csv`.

### 2.3 Listado completo del catálogo

- **`reports/catalogo.md`** — resumen por calidad, por país y por categoría.
- **`reports/catalogo.csv`** — los 6.534 canales, uno por fila
  (`id, nombre, pais, categoria, calidad, url, logo`).

Sirve para buscar un canal puntual, contar cuántos hay de un país o revisar
la calidad antes de publicar.

### 2.4 Historial

- `reports/INDICE.md` — tabla acumulada: fecha, total, diferencia, altas,
  bajas y link a cada reporte.
- `reports/update-report-AAAAMMDD-HHMM.md` — copia de cada reporte, para
  comparar entre semanas.

---

## 3. Versión: paso obligatorio antes de publicar

La app **solo ofrece actualizar** un plugin si la `version` remota es mayor
que la instalada (comparación semántica `1.0.0` → `1.0.1`).

1. Editar `VERSION` (una sola línea):

   ```
   1.0.1
   ```

2. Correr el refresh (o al menos `py -3 scripts\build_catalog.py` y
   `build.ps1`). El `manifest.json` toma la versión de ese archivo.

Regla práctica: **cada publicación sube la versión**, aunque solo cambien
 URLs. Si no se sube, la app no muestra la actualización.

---

## 4. Publicar

Subir al mismo hosting HTTPS estos archivos:

- `manifest.json`
- `plugin.dex`
- `VERSION` (opcional, informativo)

Luego instalar/actualizar en moai3 con la URL del `manifest.json` o del
`plugin.dex`.

---

## 5. Si algo sale mal

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| El refresh aborta en validación | Red caída o fuente lenta | Volver a correr; revisar `data/validate.log` |
| "Muy pocos streams válidos" | La fuente devolvió un archivo vacío/cambió | Revisar `data/index.m3u`; reintentar más tarde |
| `d8` falla | SDK/JDK mal configurado | Revisar rutas en `build.ps1` |
| La app no ve la actualización | No se subió `VERSION` | Subir versión y republicar |
| Un canal no anda | Link caído después de validar | Revalidar; si persiste, queda fuera en el próximo update |

---

## 6. Frecuencia recomendada

- **Semanal o quincenal**: los enlaces públicos se caen seguido.
- **Antes de una publicación**: siempre correr el refresh y revisar el
  resumen.
- Si no se puede correr seguido, avisar en el README que el catálogo es una
  foto con fecha.
