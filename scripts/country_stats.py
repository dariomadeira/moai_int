import json, re
from collections import Counter, defaultdict
cat = json.load(open("data/catalog.json", encoding="utf-8"))
name = {}
for line in open("data/working.jsonl", encoding="utf-8"):
    r=json.loads(line)
    if r.get("ok"): name[r["url"]]=r["name"]
real = {}
for line in open("data/quality.jsonl", encoding="utf-8"):
    r=json.loads(line); real[r["url"]]=r

def meta(n,u):
    m=re.search(r"(\d{3,4})\s*[pP]\b",n)
    if m: return int(m.group(1))
    low=n.lower()
    if re.search(r"\b(4k|2160p?|uhd)\b",low): return 2160
    if re.search(r"\b(fhd|full\s*hd)\b",low): return 1080
    if re.search(r"\b(u?hd)\b",low): return 720
    m=re.search(r"(2160|1080|720|576|540|480|360|240)p",u,re.I)
    return int(m.group(1)) if m else None

def h(c):
    rh=real.get(c["url"],{}).get("height")
    return rh if rh else meta(name.get(c["url"],c["nombre"]),c["url"])

tot = Counter(); hi = Counter()
for c in cat:
    tot[c["pais"]] += 1
    if (h(c) or 0) >= 720: hi[c["pais"]] += 1

rows = sorted(tot.items(), key=lambda kv: (-kv[1], kv[0]))
print("PAISES:", len(rows), "| canales:", sum(tot.values()), "| >=720p:", sum(hi.values()))
print()
print("%-28s %5s %6s %6s" % ("PAIS", "TOTAL", ">=720", "%"))
for p, n in rows[:45]:
    print("%-28s %5d %6d %5.1f%%" % (p, n, hi[p], hi[p]*100.0/n))
rest = rows[45:]
print()
print("RESTO (%d paises, %d canales):" % (len(rest), sum(n for _, n in rest)))
line = []
for p, n in rest:
    line.append("%s (%d)" % (p, n))
print(", ".join(line))

# CSV completo
import csv
with open("data/paises.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["pais","canales","canales_720p_o_mas","porcentaje_720p"])
    for p, n in rows:
        w.writerow([p, n, hi[p], round(hi[p]*100.0/n, 1)])
