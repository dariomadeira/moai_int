import json, re
from collections import Counter

cat = json.load(open("data/catalog.json", encoding="utf-8"))
work = {}
for line in open("data/working.jsonl", encoding="utf-8"):
    r = json.loads(line)
    if r.get("ok"):
        work[r["url"]] = r["name"]

def res_of(name, url):
    # prioridad: resolucion explicita en el nombre original
    m = re.search(r"(\d{3,4})\s*[pP]\b", name)
    if m:
        return int(m.group(1))
    n = name.lower()
    if re.search(r"\b(4k|2160p?|uhd)\b", n):
        return 2160
    if re.search(r"\b(fhd|full\s*hd)\b", n):
        return 1080
    if re.search(r"\b(u?hd)\b", n):
        return 720
    # a veces la resolucion esta en la URL
    m = re.search(r"(2160|1080|720|576|540|480|360|240)p", url, re.I)
    if m:
        return int(m.group(1))
    return None

buckets = Counter()
detail = {}
missing = []
for c in cat:
    orig = work.get(c["url"], c["nombre"])
    r = res_of(orig, c["url"])
    if r is None:
        missing.append((c["pais"], c["nombre"], orig))
        buckets["sin dato"] += 1
        continue
    if r >= 2160: k = "2160p+ (4K)"
    elif r >= 1080: k = "1080p"
    elif r >= 720: k = "720p"
    elif r >= 576: k = "576p"
    elif r >= 480: k = "480p"
    elif r >= 360: k = "360p"
    else: k = "<=240p"
    buckets[k] += 1

print("TOTAL", len(cat))
for k in ["2160p+ (4K)","1080p","720p","576p","480p","360p","<=240p","sin dato"]:
    print(f"{k:14s} {buckets[k]:5d}  {buckets[k]*100.0/len(cat):5.1f}%")
p720 = buckets["2160p+ (4K)"]+buckets["1080p"]+buckets["720p"]
print(">=720p:", p720, f"({p720*100.0/len(cat):.1f}%)")
print("sin dato (muestra):", missing[:10])
