import json, re
from collections import Counter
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

for pais in ["Argentina","Estados Unidos","España","Chile","Brasil","India","México","Perú","Colombia","Uruguay"]:
    cs=[c for c in cat if c["pais"]==pais]
    if not cs: continue
    ge=sum(1 for c in cs if (h(c) or 0)>=720)
    unk=sum(1 for c in cs if h(c) is None)
    print("%-15s %4d canales | >=720p %4d (%4.1f%%) | sin dato %d" % (pais,len(cs),ge,ge*100.0/len(cs),unk))
