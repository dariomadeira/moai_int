# -*- coding: utf-8 -*-
"""Compara dos snapshots de data/catalog.json y genera un reporte legible.

Uso:
  py -3 scripts/diff_catalog.py [viejo.json] [nuevo.json] [salida.md]

Por defecto:
  viejo  = data/catalog.prev.json
  nuevo  = data/catalog.json
  salida = data/update-report.md
"""
import csv
import json
import os
import shutil
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
REPORTS = os.path.join(ROOT, "reports")

OLD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, "catalog.prev.json")
NEW = sys.argv[2] if len(sys.argv) > 2 else os.path.join(DATA, "catalog.json")
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(REPORTS, "update-report.md")
LIMIT = 300


def load(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def cell(v):
    if v is None:
        return ""
    return str(v).replace("|", "\\|").replace("\n", " ")


def table(headers, rows):
    out = []
    out.append("| " + " | ".join(headers) + " |")
    out.append("|" + "|".join(["---"] * len(headers)) + "|")
    for r in rows:
        out.append("| " + " | ".join(cell(x) for x in r) + " |")
    return "\n".join(out)


def truncated(rows, total, label):
    if total <= len(rows):
        return ""
    return ("\n\n> Mostrando %d de %d %s. El detalle completo está en "
            "`data/update-report.csv`.\n" % (len(rows), total, label))


def main():
    os.makedirs(REPORTS, exist_ok=True)
    if not os.path.exists(NEW):
        print("No existe el catálogo nuevo: %s" % NEW)
        return 1
    if not os.path.exists(OLD):
        print("No hay catálogo anterior (%s); primer update, no hay diff." % OLD)
        return 0

    old = load(OLD)
    new = load(NEW)
    old_by_id = {c.get("id"): c for c in old if c.get("id")}
    new_by_id = {c.get("id"): c for c in new if c.get("id")}
    old_by_url = {}
    for c in old:
        if c.get("url"):
            old_by_url.setdefault(c["url"], []).append(c)
    new_by_url = {}
    for c in new:
        if c.get("url"):
            new_by_url.setdefault(c["url"], []).append(c)

    added_ids = [i for i in new_by_id if i not in old_by_id]
    removed_ids = [i for i in old_by_id if i not in new_by_id]
    common_ids = [i for i in new_by_id if i in old_by_id]

    added = [new_by_id[i] for i in added_ids]
    removed = [old_by_id[i] for i in removed_ids]

    url_changes = []
    field_changes = []
    quality_changes = []
    for i in common_ids:
        a, b = old_by_id[i], new_by_id[i]
        if (a.get("url") or "") != (b.get("url") or ""):
            url_changes.append((b, a.get("url"), b.get("url")))
        for field in ("nombre", "categoria", "pais"):
            if (a.get(field) or "") != (b.get(field) or ""):
                field_changes.append((b, field, a.get(field), b.get(field)))
        if "calidad" in a or "calidad" in b:
            if a.get("calidad") != b.get("calidad"):
                quality_changes.append((b, a.get("calidad"), b.get("calidad")))

    # Posibles renombrados: id cambió pero la URL es la misma.
    removed_urls = {c.get("url") for c in removed if c.get("url")}
    possible_renames = []
    for c in added:
        u = c.get("url")
        if u and u in removed_urls:
            possible_renames.append((c, old_by_url.get(u, [None])[0]))

    # Mismo nombre+país que una baja, pero id distinto.
    removed_np = {}
    for c in removed:
        removed_np.setdefault(((c.get("nombre") or "").lower(), c.get("pais") or ""), c)
    id_changes = []
    for c in added:
        k = ((c.get("nombre") or "").lower(), c.get("pais") or "")
        if k in removed_np:
            id_changes.append((c, removed_np[k]))

    added.sort(key=lambda c: ((c.get("pais") or "").lower(), (c.get("nombre") or "").lower()))
    removed.sort(key=lambda c: ((c.get("pais") or "").lower(), (c.get("nombre") or "").lower()))
    url_changes.sort(key=lambda x: ((x[0].get("pais") or "").lower(), (x[0].get("nombre") or "").lower()))
    field_changes.sort(key=lambda x: ((x[0].get("pais") or "").lower(), (x[0].get("nombre") or "").lower(), x[1]))
    possible_renames.sort(key=lambda x: ((x[0].get("pais") or "").lower(), (x[0].get("nombre") or "").lower()))
    id_changes.sort(key=lambda x: ((x[0].get("pais") or "").lower(), (x[0].get("nombre") or "").lower()))

    now = datetime.now()
    total_old, total_new = len(old), len(new)
    delta = total_new - total_old
    sign = "+" if delta > 0 else ""

    lines = []
    lines.append("# Reporte de actualización del catálogo")
    lines.append("")
    lines.append("- **Generado:** %s" % now.strftime("%Y-%m-%d %H:%M"))
    lines.append("- **Anterior:** `%s`" % os.path.basename(OLD))
    lines.append("- **Nuevo:** `%s`" % os.path.basename(NEW))
    lines.append("")
    lines.append("## Resumen")
    lines.append("")
    lines.append("| Métrica | Valor |")
    lines.append("|---|---:|")
    lines.append("| Canales antes | %d |" % total_old)
    lines.append("| Canales ahora | %d |" % total_new)
    lines.append("| Diferencia | %s%d |" % (sign, delta))
    lines.append("| Altas | %d |" % len(added))
    lines.append("| Bajas | %d |" % len(removed))
    lines.append("| Cambios de URL | %d |" % len(url_changes))
    lines.append("| Cambios de nombre/país/categoría | %d |" % len(field_changes))
    lines.append("| Cambios de calidad | %d |" % len(quality_changes))
    lines.append("| Posibles renombrados (misma URL) | %d |" % len(possible_renames))
    lines.append("| Mismo nombre/país con ID nuevo | %d |" % len(id_changes))
    lines.append("| Sin cambios | %d |" % (len(common_ids) - len({x[0]["id"] for x in url_changes} | {x[0]["id"] for x in field_changes})))
    lines.append("")

    if added:
        lines.append("## Altas (%d)" % len(added))
        lines.append("")
        rows = []
        for c in added[:LIMIT]:
            q = c.get("calidad")
            rows.append((c.get("id"), c.get("nombre"), c.get("pais"), c.get("categoria"),
                         ("%sp" % q) if q else "", c.get("url")))
        lines.append(table(["ID", "Nombre", "País", "Categoría", "Calidad", "URL"], rows))
        lines.append(truncated(rows, len(added), "altas"))
        lines.append("")

    if removed:
        lines.append("## Bajas (%d)" % len(removed))
        lines.append("")
        lines.append("Canales que ya no están en la fuente o que no pasaron la validación. "
                     "Son esperables por link rot; si una baja importante se repite, revisar la fuente.")
        lines.append("")
        rows = []
        for c in removed[:LIMIT]:
            rows.append((c.get("id"), c.get("nombre"), c.get("pais"), c.get("categoria"), c.get("url")))
        lines.append(table(["ID", "Nombre", "País", "Categoría", "URL anterior"], rows))
        lines.append(truncated(rows, len(removed), "bajas"))
        lines.append("")

    if url_changes:
        lines.append("## Cambios de URL (%d)" % len(url_changes))
        lines.append("")
        lines.append("Mismo canal e ID, pero el stream cambió de CDN o de URL. No requiere acción.")
        lines.append("")
        rows = []
        for c, before, after in url_changes[:LIMIT]:
            rows.append((c.get("id"), c.get("nombre"), c.get("pais"), before, after))
        lines.append(table(["ID", "Nombre", "País", "URL anterior", "URL nueva"], rows))
        lines.append(truncated(rows, len(url_changes), "cambios"))
        lines.append("")

    if field_changes:
        lines.append("## Cambios de nombre, país o categoría (%d)" % len(field_changes))
        lines.append("")
        rows = []
        for c, field, before, after in field_changes[:LIMIT]:
            rows.append((c.get("id"), c.get("nombre"), field, before, after))
        lines.append(table(["ID", "Nombre actual", "Campo", "Antes", "Ahora"], rows))
        lines.append(truncated(rows, len(field_changes), "cambios"))
        lines.append("")

    if quality_changes:
        lines.append("## Cambios de calidad (%d)" % len(quality_changes))
        lines.append("")
        rows = []
        for c, before, after in quality_changes[:LIMIT]:
            rows.append((c.get("id"), c.get("nombre"), c.get("pais"),
                         ("%sp" % before) if before else "sin dato",
                         ("%sp" % after) if after else "sin dato"))
        lines.append(table(["ID", "Nombre", "País", "Antes", "Ahora"], rows))
        lines.append(truncated(rows, len(quality_changes), "cambios"))
        lines.append("")

    if possible_renames:
        lines.append("## Posibles renombrados, misma URL (%d)" % len(possible_renames))
        lines.append("")
        lines.append("La URL es la misma pero cambió el ID (normalmente por un cambio de nombre). "
                     "Si el canal estaba en favoritos, ese favorito puede quedar huérfano.")
        lines.append("")
        rows = []
        for c, oldc in possible_renames[:LIMIT]:
            rows.append((oldc.get("id") if oldc else "", oldc.get("nombre") if oldc else "",
                         c.get("id"), c.get("nombre"), c.get("pais")))
        lines.append(table(["ID anterior", "Nombre anterior", "ID nuevo", "Nombre nuevo", "País"], rows))
        lines.append(truncated(rows, len(possible_renames), "renombrados"))
        lines.append("")

    if id_changes:
        lines.append("## Mismo nombre y país, ID nuevo (%d)" % len(id_changes))
        lines.append("")
        rows = []
        for c, oldc in id_changes[:LIMIT]:
            rows.append((oldc.get("id"), c.get("id"), c.get("nombre"), c.get("pais"),
                         oldc.get("url"), c.get("url")))
        lines.append(table(["ID anterior", "ID nuevo", "Nombre", "País", "URL anterior", "URL nueva"], rows))
        lines.append(truncated(rows, len(id_changes), "cambios"))
        lines.append("")

    if not (added or removed or url_changes or field_changes or quality_changes):
        lines.append("## Sin cambios")
        lines.append("")
        lines.append("El catálogo quedó igual que el snapshot anterior.")
        lines.append("")

    text = "\n".join(lines) + "\n"
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    stamp = now.strftime("%Y%m%d-%H%M")
    hist = os.path.join(REPORTS, "update-report-%s.md" % stamp)
    try:
        shutil.copyfile(OUT, hist)
    except Exception:
        hist = None

    # CSV completo
    csv_path = os.path.join(REPORTS, "update-report.csv")
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["tipo", "id", "nombre_antes", "nombre_ahora", "pais_antes", "pais_ahora",
                    "categoria_antes", "categoria_ahora", "url_antes", "url_ahora",
                    "calidad_antes", "calidad_ahora", "detalle"])
        for c in added:
            w.writerow(["alta", c.get("id"), "", c.get("nombre"), "", c.get("pais"),
                        "", c.get("categoria"), "", c.get("url"), "", c.get("calidad"), ""])
        for c in removed:
            w.writerow(["baja", c.get("id"), c.get("nombre"), "", c.get("pais"), "",
                        c.get("categoria"), "", c.get("url"), "", c.get("calidad"), "", ""])
        for c, before, after in url_changes:
            w.writerow(["cambio_url", c.get("id"), c.get("nombre"), c.get("nombre"),
                        c.get("pais"), c.get("pais"), c.get("categoria"), c.get("categoria"),
                        before, after, "", "", ""])
        for c, field, before, after in field_changes:
            w.writerow(["cambio_campo", c.get("id"), c.get("nombre"), c.get("nombre"),
                        c.get("pais"), c.get("pais"), c.get("categoria"), c.get("categoria"),
                        c.get("url"), c.get("url"), "", "", "%s: %s -> %s" % (field, before, after)])
        for c, before, after in quality_changes:
            w.writerow(["cambio_calidad", c.get("id"), c.get("nombre"), c.get("nombre"),
                        c.get("pais"), c.get("pais"), c.get("categoria"), c.get("categoria"),
                        c.get("url"), c.get("url"), before, after, ""])
        for c, oldc in possible_renames:
            w.writerow(["posible_renombrado", c.get("id"), oldc.get("nombre") if oldc else "",
                        c.get("nombre"), c.get("pais"), c.get("pais"), "", c.get("categoria"),
                        oldc.get("url") if oldc else "", c.get("url"), "", "", ""])
        for c, oldc in id_changes:
            w.writerow(["id_nuevo", c.get("id"), c.get("nombre"), c.get("nombre"),
                        c.get("pais"), c.get("pais"), "", c.get("categoria"),
                        oldc.get("url"), c.get("url"), "", "", "ID anterior: %s" % oldc.get("id")])

    # Indice acumulado de updates
    index_path = os.path.join(REPORTS, "INDICE.md")
    new_index = not os.path.exists(index_path)
    with open(index_path, "a", encoding="utf-8", newline="\n") as f:
        if new_index:
            f.write("# Indice de actualizaciones — moai_int\n\n")
            f.write("| Fecha | Canales | Diferencia | Altas | Bajas | URL | Reporte |\n")
            f.write("|---|---:|---:|---:|---:|---:|---|\n")
        link = os.path.basename(hist) if hist else os.path.basename(OUT)
        f.write("| %s | %d | %s%d | %d | %d | %d | [%s](%s) |\n"
                % (now.strftime("%Y-%m-%d %H:%M"), total_new, sign, delta,
                   len(added), len(removed), len(url_changes),
                   now.strftime("%Y-%m-%d %H:%M"), link))

    print("Reporte: %s" % OUT)
    if hist:
        print("Histórico: %s" % hist)
    print("CSV: %s" % csv_path)
    print("Resumen: %d -> %d (%s%d) | altas=%d bajas=%d url=%d campos=%d calidad=%d"
          % (total_old, total_new, sign, delta, len(added), len(removed),
             len(url_changes), len(field_changes), len(quality_changes)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
