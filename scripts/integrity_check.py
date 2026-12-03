import json, hashlib, os
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen

man = json.load(open("manifest.json", encoding="utf-8"))
cat = json.load(open("data/catalog.json", encoding="utf-8"))
sha = hashlib.sha256(open("plugin.dex", "rb").read()).hexdigest()
print("sha manifest:", man["sha256"])
print("sha real    :", sha, "OK" if sha == man["sha256"] else "MISMATCH")
print("canales:", len(man["canales"]), "catalog:", len(cat))
ids = [c["id"] for c in man["canales"]]
print("ids unicos:", len(set(ids)) == len(ids))
# los canales del manifest deben existir en el catalogo Java
catids = {c["id"] for c in cat}
print("manifest==catalog:", catids == set(ids))
# URLs unicas
urls = [c["url"] for c in cat]
print("urls unicas:", len(set(urls)) == len(urls), len(set(urls)))
# categorias/paises vacios
print("sin pais:", sum(1 for c in man["canales"] if not c["pais"]))
print("sin logo:", sum(1 for c in man["canales"] if not c["logo"]))
print("sin flag:", sum(1 for c in man["canales"] if not c["flag"]))
print("http://:", sum(1 for c in cat if c["url"].startswith("http://")))

# banderas: comprobar todas las que se usan
flags = sorted({c["flag"] for c in man["canales"] if c["flag"]})
def head(u):
    try:
        with urlopen(Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=10) as r:
            return (r.status, u)
    except Exception as e:
        return (getattr(e, "code", str(e)), u)
with ThreadPoolExecutor(max_workers=30) as ex:
    res = list(ex.map(head, flags))
bad = [r for r in res if not (isinstance(r[0], int) and r[0] < 400)]
print("banderas:", len(flags), "malas:", len(bad))
for b in bad[:20]:
    print("  ", b)

# tamanos de metodos del chunk (heuristica por lineas de cada metodo)
src = open("src/plugin/java/com/infomak/moai/intl/MoaiIntCatalog.java", encoding="utf-8").read()
print("chunk methods:", src.count("private static Object[][] chunk"))
print("max line len:", max(len(l) for l in src.splitlines()))
