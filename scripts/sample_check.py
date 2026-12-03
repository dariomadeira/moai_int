import json, random, sys, os
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
import validate_streams as V

cat = json.load(open("data/catalog.json", encoding="utf-8"))
random.seed(42)
sample = random.sample(cat, 40)

def probe(c):
    r = V.check(c["url"])
    return (r["ok"], r["status"], c["pais"], c["nombre"], c["url"], r["note"])

with ThreadPoolExecutor(max_workers=20) as ex:
    res = list(ex.map(probe, sample))
ok = sum(1 for r in res if r[0])
print("PLAYBACK %d/%d" % (ok, len(res)))
for r in res:
    if not r[0]:
        print("  FALLA", r[2], "|", r[3], "|", r[4], "|", r[5])
print("OK sample:", ", ".join(r[3] for r in res if r[0])[:400])

# flags
flags = ["https://flagcdn.com/w80/ar.png", "https://flagcdn.com/w80/us.png", "https://flagcdn.com/w80/in.png"]
for u in flags:
    try:
        import urllib.request
        req = urllib.request.Request(u, headers={"User-Agent": V.UA})
        with urllib.request.urlopen(req, timeout=10) as resp:
            print("FLAG", resp.status, resp.headers.get("Content-Type"), len(resp.read(64)), u)
    except Exception as e:
        print("FLAG ERR", u, e)

# logos de la muestra
def logo(c):
    if not c["logo"]:
        return (True, "sin-logo", c["nombre"])
    try:
        import urllib.request
        req = urllib.request.Request(c["logo"], headers={"User-Agent": V.UA})
        with urllib.request.urlopen(req, timeout=8) as resp:
            return (resp.status < 400, resp.status, c["nombre"])
    except Exception as e:
        return (False, str(e)[:40], c["nombre"])
with ThreadPoolExecutor(max_workers=20) as ex:
    lr = list(ex.map(logo, sample[:20]))
print("LOGOS %d/%d" % (sum(1 for x in lr if x[0]), len(lr)))
for x in lr:
    if not x[0]:
        print("  logo fail:", x[2], x[1])
