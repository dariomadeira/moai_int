import json, re
from collections import Counter

cat = json.load(open("data/catalog.json", encoding="utf-8"))
name = {}
for line in open("data/working.jsonl", encoding="utf-8"):
    r = json.loads(line)
    if r.get("ok"):
        name[r["url"]] = r["name"]
real = {}
for line in open("data/quality.jsonl", encoding="utf-8"):
    r = json.loads(line)
    real[r["url"]] = r

def meta_height(n, url):
    m = re.search(r"(\d{3,4})\s*[pP]\b", n)
    if m: return int(m.group(1))
    low = n.lower()
    if re.search(r"\b(4k|2160p?|uhd)\b", low): return 2160
    if re.search(r"\b(fhd|full\s*hd)\b", low): return 1080
    if re.search(r"\b(u?hd)\b", low): return 720
    m = re.search(r"(2160|1080|720|576|540|480|360|240)p", url, re.I)
    if m: return int(m.group(1))
    return None

def bucket(h):
    if h is None: return "sin dato"
    if h >= 2160: return "4K (2160p+)"
    if h >= 1080: return "1080p"
    if h >= 720: return "720p"
    if h >= 576: return "576p"
    if h >= 480: return "480p"
    if h >= 360: return "360p"
    return "<=240p"

order = ["4K (2160p+)","1080p","720p","576p","480p","360p","<=240p","sin dato"]
real_b = Counter(); meta_b = Counter(); comb_b = Counter()
real_known = 0
for c in cat:
    r = real.get(c["url"], {})
    rh = r.get("height")
    orig = name.get(c["url"], c["nombre"])
    mh = meta_height(orig, c["url"])
    if rh:
        real_known += 1
        real_b[bucket(rh)] += 1
        comb_b[bucket(rh)] += 1
    else:
        meta_b[bucket(mh)] += 1
        comb_b[bucket(mh)] += 1
        if mh: real_b["sin dato"] += 1
        else: real_b["sin dato"] += 1

tot = len(cat)
def show(title, b):
    print("\n" + title)
    for k in order:
        if b[k]:
            print("  %-13s %5d  %5.1f%%" % (k, b[k], b[k]*100.0/tot))

print("TOTAL", tot)
show("A) Resolucion REAL leida del master HLS (solo donde el master la declara):", real_b)
print("   (canales con RESOLUTION real: %d, %.1f%%)" % (real_known, real_known*100.0/tot))
show("B) Solo por nombre/URL (canales sin RESOLUTION en el master):", meta_b)
show("C) COMBINADO (real si existe, si no nombre/URL):", comb_b)

ge720_real = real_b["4K (2160p+)"] + real_b["1080p"] + real_b["720p"]
ge720_all = comb_b["4K (2160p+)"] + comb_b["1080p"] + comb_b["720p"]
print("\n>=720p SOLO con dato real: %d de %d (%.1f%% de esos %d)" % (ge720_real, real_known, ge720_real*100.0/real_known, real_known))
print(">=720p TOTAL estimado:     %d de %d (%.1f%%)" % (ge720_all, tot, ge720_all*100.0/tot))
print("sin dato TOTAL:            %d (%.1f%%)" % (comb_b["sin dato"], comb_b["sin dato"]*100.0/tot))

# estados del probe
st = Counter(str(real.get(c["url"], {}).get("status")) for c in cat)
print("\nHTTP al releer el master:", dict(st))
notes = Counter(real.get(c["url"], {}).get("note","") for c in cat)
print("notas:", dict(notes.most_common(6)))
