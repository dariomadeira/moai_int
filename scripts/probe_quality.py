# -*- coding: utf-8 -*-
"""Lee el master HLS de cada canal y extrae la resolucion declarada (RESOLUTION=WxH)."""
import json, re, ssl, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.request import Request, urlopen

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36")
CTX = ssl.create_default_context()
CTX_NV = ssl._create_unverified_context()
RES = re.compile(rb"RESOLUTION=(\d+)x(\d+)", re.I)

cat = json.load(open("data/catalog.json", encoding="utf-8"))

def fetch(url, verify=True):
    req = Request(url, headers={
        "User-Agent": UA, "Accept": "*/*",
        "Accept-Encoding": "identity", "Connection": "close",
        "Range": "bytes=0-131071",
    })
    with urlopen(req, timeout=10, context=CTX if verify else CTX_NV) as r:
        return r.status, r.read(131072)

def probe(c):
    heights = []
    note = ""
    status = None
    for verify in (True, False):
        try:
            status, data = fetch(c["url"], verify)
            hs = [int(h) for w, h in RES.findall(data)]
            if hs:
                heights.extend(hs)
            if b"#EXT-X-STREAM-INF" in data and not hs:
                note = "master-sin-resolucion"
            break
        except Exception as e:
            note = str(e)[:60]
    return {
        "id": c["id"], "url": c["url"], "status": status,
        "height": max(heights) if heights else None,
        "variants": len(heights), "note": note,
    }

t0 = time.time()
out = []
with ThreadPoolExecutor(max_workers=150) as ex:
    futs = [ex.submit(probe, c) for c in cat]
    for i, f in enumerate(as_completed(futs), 1):
        out.append(f.result())
        if i % 500 == 0:
            print("  %d/%d %.0fs" % (i, len(cat), time.time() - t0), flush=True)

out.sort(key=lambda x: x["id"])
with open("data/quality.jsonl", "w", encoding="utf-8") as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
known = sum(1 for r in out if r["height"])
print("LISTO %d canales, con RESOLUTION real: %d (%.0fs)" % (len(out), known, time.time() - t0))
