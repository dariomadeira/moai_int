# -*- coding: utf-8 -*-
"""Genera un reporte legible del catalogo actual.

Salida:
  reports/catalogo.md    resumen por calidad, pais y categoria
  reports/catalogo.csv   listado completo de canales

Toma la resolucion real del master HLS (data/quality.jsonl) cuando existe;
si no, usa la declarada en el nombre/URL (campo "calidad" del catalogo).
"""
import csv
import json
import os
import re
from collections import Counter
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
REPORTS = os.path.join(ROOT, "reports")

CAT = os.path.join(DATA, "catalog.json")
QUALITY = os.path.join(DATA, "quality.jsonl")
OUT_MD = os.path.join(REPORTS, "catalogo.md")
OUT_CSV = os.path.join(REPORTS, "catalogo.csv")

ORDER = ["4K (2160p+)", "1080p", "720p", "576p", "480p", "360p", "<=240p", "Sin dato"]


def bucket(h):
    if not h:
        return "Sin dato"
    if h >= 2160:
        return "4K (2160p+)"
    if h >= 1080:
        return "1080p"
    if h >= 720:
        return "720p"
    if h >= 576:
        return "576p"
    if h >= 480:
        return "480p"
    if h >= 360:
        return "360p"
    return "<=240p"


def load_quality():
    real = {}
    if os.path.exists(QUALITY):
        with open(QUALITY, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("height"):
                    real[r.get("url")] = int(r["height"])
    return real


def cell(v):
    return str(v if v is not None else "").replace("|", "\\|").replace("\n", " ")


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(cell(x) for x in r) + " |")
    return "\n".join(out)


def main():
    os.makedirs(REPORTS, exist_ok=True)
    with open(CAT, "r", encoding="utf-8") as f:
        cat = json.load(f)
    real = load_quality()

    for c in cat:
        h = real.get(c.get("url")) or c.get("calidad")
        c["_h"] = int(h) if h else None
        c["_b"] = bucket(c["_h"])

    total = len(cat)
    ge720 = sum(1 for c in cat if c["_h"] and c["_h"] >= 720)
    unknown = sum(1 for c in cat if not c["_h"])
    known = total - unknown
    real_known = sum(1 for c in cat if real.get(c.get("url")))

    # calidad
    qb = Counter(c["_b"] for c in cat)
    qrows = []
    for k in ORDER:
        if qb[k]:
            qrows.append((k, qb[k], "%.1f%%" % (qb[k] * 100.0 / total)))

    # paises
    by_country = {}
    for c in cat:
        by_country.setdefault(c.get("pais") or "Sin pais", []).append(c)
    country_rows = []
    for p, cs in sorted(by_country.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        n = len(cs)
        hi = sum(1 for c in cs if c["_h"] and c["_h"] >= 720)
        unk = sum(1 for c in cs if not c["_h"])
        country_rows.append((p, n, hi, "%.1f%%" % (hi * 100.0 / n), unk))

    # categorias
    by_cat = {}
    for c in cat:
        by_cat.setdefault(c.get("categoria") or "General", []).append(c)
    cat_rows = []
    for k, cs in sorted(by_cat.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        n = len(cs)
        hi = sum(1 for c in cs if c["_h"] and c["_h"] >= 720)
        cat_rows.append((k, n, hi, "%.1f%%" % (hi * 100.0 / n)))

    now = datetime.now()
    lines = []
    lines.append("# Catalogo moai_int")
    lines.append("")
    lines.append("- **Generado:** %s" % now.strftime("%Y-%m-%d %H:%M"))
    lines.append("- **Canales:** %d" % total)
    lines.append("- **Paises/territorios:** %d" % len(by_country))
    lines.append("- **Categorias:** %d" % len(by_cat))
    lines.append("- **Con resolucion conocida:** %d (master HLS: %d)"
                 % (known, real_known))
    lines.append("")
    lines.append("## Calidad")
    lines.append("")
    lines.append(table(["Calidad", "Canales", "%"], qrows))
    lines.append("")
    lines.append("**720p o mas: %d de %d (%.1f%%).** Sin dato: %d (%.1f%%)."
                 % (ge720, total, ge720 * 100.0 / total,
                    unknown, unknown * 100.0 / total))
    lines.append("")
    lines.append("> \"Calidad\" es la resolucion declarada por el master HLS; "
                 "si el master no la informa, se usa la del nombre/URL de origen.")
    lines.append("")
    lines.append("## Por pais")
    lines.append("")
    lines.append(table(["Pais", "Canales", ">=720p", "%", "Sin dato"], country_rows))
    lines.append("")
    lines.append("## Por categoria")
    lines.append("")
    lines.append(table(["Categoria", "Canales", ">=720p", "%"], cat_rows))
    lines.append("")
    lines.append("## Listado completo")
    lines.append("")
    lines.append("El listado canal por canal esta en `reports/catalogo.csv` "
                 "(columnas: id, nombre, pais, categoria, calidad, url, logo).")
    lines.append("")
    text = "\n".join(lines) + "\n"
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "nombre", "pais", "categoria", "calidad", "url", "logo"])
        for c in cat:
            w.writerow([c.get("id"), c.get("nombre"), c.get("pais"),
                        c.get("categoria"), c["_b"],
                        c.get("url"), c.get("logo")])

    print("catalogo.md: %d canales | >=720p: %d (%.1f%%) | paises: %d"
          % (total, ge720, ge720 * 100.0 / total, len(by_country)))
    print("CSV: %s" % OUT_CSV)


if __name__ == "__main__":
    main()
