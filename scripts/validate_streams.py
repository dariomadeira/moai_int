# -*- coding: utf-8 -*-
"""Valida los streams unicos de world_ip_tv y deja un JSONL con los que andan.

Uso: py -3 scripts/validate_streams.py [input.m3u] [output.jsonl] [workers]
"""
import sys, os, re, json, time, ssl, socket
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INP = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "index.m3u")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "data", "working.jsonl")
WORKERS = int(sys.argv[3]) if len(sys.argv) > 3 else 150

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36")

CTX = ssl.create_default_context()
CTX_NOVERIFY = ssl._create_unverified_context()


def parse_playlist(path):
    items = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#EXTINF"):
            comma = line.rfind(",")
            meta = line[:comma]
            name = line[comma + 1:].strip()
            logo = ""
            group = ""
            m = re.search(r'tvg-logo="([^"]*)"', meta)
            if m:
                logo = m.group(1).strip()
            m = re.search(r'group-title="([^"]*)"', meta)
            if m:
                group = m.group(1).strip()
            url = ""
            j = i + 1
            while j < len(lines):
                cand = lines[j].strip()
                if cand and not cand.startswith("#"):
                    url = cand
                    break
                j += 1
            if url:
                items.append({"name": name, "logo": logo, "group": group, "url": url})
            i = j
        i += 1
    return items


def looks_like_hls(data, content_type):
    head = data[:4096]
    if b"#EXTM3U" in head:
        return True
    if b"#EXT-X-" in head:
        return True
    ct = (content_type or "").lower()
    return "mpegurl" in ct or "vnd.apple" in ct


def fetch(url, use_range=True, verify=True):
    headers = {
        "User-Agent": UA,
        "Accept": "*/*",
        "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
        "Accept-Encoding": "identity",
        "Connection": "close",
    }
    if use_range:
        headers["Range"] = "bytes=0-4095"
    req = Request(url, headers=headers)
    ctx = CTX if verify else CTX_NOVERIFY
    with urlopen(req, timeout=9, context=ctx) as resp:
        status = getattr(resp, "status", 200)
        ct = resp.headers.get("Content-Type", "")
        data = resp.read(4096)
        return status, ct, data


def check(url):
    t0 = time.time()
    status = None
    note = ""
    ok = False
    # 1) Range request
    try:
        status, ct, data = fetch(url, True, True)
        ok = (200 <= status < 300) and looks_like_hls(data, ct)
        if not ok:
            note = "range:%s:%s" % (status, (ct or "")[:40])
    except HTTPError as e:
        status = e.code
        note = "httperror:%s" % e.code
    except (URLError, socket.timeout, OSError) as e:
        note = "neterr:%s" % str(e)[:80]
    except Exception as e:
        note = "err:%s" % str(e)[:80]

    # 2) Reintento sin Range (muchos CDN rechazan Range en playlists)
    if not ok:
        try:
            status, ct, data = fetch(url, False, True)
            ok = (200 <= status < 300) and looks_like_hls(data, ct)
            if not ok:
                note += " | plain:%s:%s" % (status, (ct or "")[:40])
            else:
                note = ""
        except (URLError, socket.timeout, OSError) as e:
            # 3) Ultimo intento sin verificar TLS
            try:
                status, ct, data = fetch(url, False, False)
                ok = (200 <= status < 300) and looks_like_hls(data, ct)
                if not ok:
                    note += " | noverify:%s:%s" % (status, (ct or "")[:40])
                else:
                    note = "tls-relaxed"
            except Exception as e2:
                note += " | noverify-err:%s" % str(e2)[:60]
        except Exception as e:
            note += " | plain-err:%s" % str(e)[:60]

    return {
        "url": url,
        "ok": ok,
        "status": status,
        "ms": int((time.time() - t0) * 1000),
        "note": note,
    }


def main():
    items = parse_playlist(INP)
    seen = {}
    order = []
    for it in items:
        u = it["url"]
        if u not in seen:
            seen[u] = it
            order.append(u)
    print("canales=%d unicos=%d workers=%d" % (len(items), len(order), WORKERS), flush=True)
    results = []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(check, u): u for u in order}
        done = 0
        for fut in as_completed(futures):
            done += 1
            try:
                r = fut.result()
            except Exception as e:
                u = futures[fut]
                r = {"url": u, "ok": False, "status": None, "ms": 0, "note": "crash:%s" % str(e)[:80]}
            r.update(seen[r["url"]])
            results.append(r)
            if done % 250 == 0 or done == len(order):
                okc = sum(1 for x in results if x["ok"])
                print("  %d/%d  ok=%d  %.1fs" % (done, len(order), okc, time.time() - t0), flush=True)

    results.sort(key=lambda r: (not r["ok"], r["group"], r["name"].lower()))
    with open(OUT, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    okc = sum(1 for x in results if x["ok"])
    print("LISTO: %d ok de %d unicos (%.1fs) -> %s" % (okc, len(order), time.time() - t0, OUT), flush=True)


if __name__ == "__main__":
    main()
