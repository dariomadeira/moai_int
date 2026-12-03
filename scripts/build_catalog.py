# -*- coding: utf-8 -*-
"""Genera el catalogo del plugin moai_int a partir de world_ip_tv.

Entrada:
  data/working.jsonl     streams validados (validate_streams.py)
  data/playlists.txt     etiqueta de grupo -> URL de origen (iptv-org)
  data/countries.json    iptv-org countries (nombre en ingles)
  data/flags_es.json     nombres de paises en espanol (flagcdn)

Salida:
  data/catalog.json
  manifest.json
  src/plugin/java/com/infomak/moai/intl/MoaiIntCatalog.java
"""
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")

PLUGIN_ID = "moai_int"
PLUGIN_NAME = "Moai Internacional"
PLUGIN_TAG = "Intl"
def _read_version():
    path = os.path.join(ROOT, "VERSION")
    try:
        with open(path, "r", encoding="utf-8") as f:
            v = f.read().strip()
        return v or "1.0.0"
    except OSError:
        return "1.0.0"


PLUGIN_VERSION = _read_version()
PLUGIN_CLASS = "com.infomak.moai.intl.MoaiIntPlugin"

FLAG_BASE = "https://flagcdn.com/w80/"

CATEGORY_ORDER = [
    "Noticias", "Deportes", "Cine y Series", "Infantil", "Documentales",
    "Musica", "Religion", "Cultura", "Variedades", "Radios", "General",
]

ADULT_RE = re.compile(
    r"(^|[\s._-])(xxx|adult|adults|porn|porno|erotic|erotica|erotico|"
    r"playboy|brazzers|hentai|sexy|sex|hot\s* tv|venus|blue hustler|"
    r"hustler|penthouse|redlight|red light|private)([\s._-]|$)",
    re.IGNORECASE,
)

QUALITY_RE = re.compile(
    r"\s*[\(\[]?\s*(4k|uhd|fhd|full\s*hd|hd|sd|"
    r"2160p?|1440p?|1080p?|720p?|576p?|540p?|480p?|360p?|240p?|\d{3,4}p)"
    r"\s*[\)\]]?\s*$",
    re.IGNORECASE,
)

TRAILING_NOISE_RE = re.compile(
    r"\s*[\(\[]\s*(backup|backup feed|feed|alternate|alt|geo|geo-blocked|"
    r"not 24/7|24/7|east feed|west feed)\s*[\)\]]\s*$",
    re.IGNORECASE,
)


def strip_accents(s):
    return "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )


def norm_key(s):
    s = strip_accents(s).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def clean_name(name):
    n = name.strip()
    n = TRAILING_NOISE_RE.sub("", n)
    prev = None
    while prev != n:
        prev = n
        n = QUALITY_RE.sub("", n).strip()
    n = re.sub(r"\s{2,}", " ", n).strip(" -_|")
    return n or name.strip()


def slugify(s, fallback="canal"):
    s = strip_accents(s).lower()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    if not s:
        s = fallback
    return s[:56].strip("_") or fallback


def resolution_score(name, url):
    m = re.search(r"(\d{3,4})\s*p", name, re.IGNORECASE)
    if m:
        try:
            v = int(m.group(1))
            if v >= 2160:
                return 5
            if v >= 1080:
                return 4
            if v >= 720:
                return 3
            if v >= 576:
                return 2
            if v >= 480:
                return 2
            return 1
        except ValueError:
            pass
    u = url.lower()
    if "1080" in u:
        return 3
    if "720" in u:
        return 2
    return 0


def detect_height(name, url):
    """Altura declarada en el nombre original o, si no, en la URL."""
    m = re.search(r"(\d{3,4})\s*[pP]\b", name)
    if m:
        try:
            return int(m.group(1))
        except ValueError:
            pass
    low = name.lower()
    if re.search(r"\b(4k|2160p?|uhd)\b", low):
        return 2160
    if re.search(r"\b(fhd|full\s*hd)\b", low):
        return 1080
    if re.search(r"\b(u?hd)\b", low):
        return 720
    m = re.search(r"(2160|1080|720|576|540|480|360|240)p", url, re.I)
    return int(m.group(1)) if m else None


def infer_category(name):
    t = " " + norm_key(name) + " "
    rules = [
        ("Radios", r" radio | radios | fm \d| \d{3,4} fm | \d{3,4} am | en vivo radio "),
        ("Deportes", r" deporte| sport| espn| dsports| directv sport| tyc sport|"
                     r" eurosport| nba| nfl| mlb| nhl| ufc| wwe| boxeo| boxing|"
                     r" futbol| soccer| gol | golf| tenis| tennis| motogp|"
                     r" formula| f1 | racing| olimp| olympic| liga | lpf|"
                     r" premier| bundesliga| mls | wnba| ncaa| cricket| rugby|"
                     r" combate| fight| wrestling"),
        ("Noticias", r" news| noticia| cnn| bbc| dw | france 24| euronews|"
                     r" al jazeera| telesur| ntn24| c5n| tn | a24| cronica|"
                     r" milenio| reforma| infobae| clarin| nacion| 24h|"
                     r" 24 horas| noticiero| weather| clima| actualidad|"
                     r" press tv| rt | trt | cgtn| nhk| abc news| nbc news|"
                     r" cbs news| sky news| newsmax| oann"),
        ("Infantil", r" kids| infantil| nino| nina| cartoon| disney| nick|"
                     r" boomerang| baby| junior| pbs kids| pokemon| anime|"
                     r" toon| infantil| chicos| familia"),
        ("Cine y Series", r" cine| cinema| movie| pelicula| film| serie|"
                     r" hbo| star channel| cinemax| tnt| universal| paramount|"
                     r" amc | sony| warner| fox | fx | axn| syfy| comedy|"
                     r" comedia| drama| thriller| terror| horror| accion|"
                     r" action| superhero| marvel| dc | starz| showtime|"
                     r" lifetime| hallmark| golden| mubi| europa europa"),
        ("Documentales", r" documental| documentary| discovery| nat geo|"
                     r" national geographic| history| historia| animal planet|"
                     r" science| ciencia| explore| planet| naturaleza|"
                     r" wild| cosmos| smithsonian"),
        ("Musica", r" music| musica| mtv| vh1| hits| top 40| videoclip|"
                     r" trace| stingray| kiss| telehit| bandamax| concierto|"
                     r" rock| pop | urbana| reggaeton| cumbia| folklore"),
        ("Religion", r" relig| god| dios| iglesia| church| cristo| christ|"
                     r" jesus| evangel| catholic| catolic| islam| quran|"
                     r" coran| faith| ewtn| 3abn| daystar| hope channel|"
                     r" trinity| tbn | solidaria| buda| buddh| hindu"),
        ("Cultura", r" cultura| cultural| arte | art | museo| teatro|"
                     r" educa| universidad| university| academia| ciencia|"
                     r" documental cultural"),
        ("Variedades", r" variedad| entretenimiento| entertainment|"
                     r" reality| talk show| cocina| food| kitchen| chef|"
                     r" viaje| travel| turismo| hogar| home| garden| jardin|"
                     r" moda| fashion| salud| health| belleza| lifestyle|"
                     r" humor| comedia"),
    ]
    for cat, pat in rules:
        if re.search(pat, t):
            return cat
    return "General"


def load_group_iso():
    path = os.path.join(DATA, "playlists.txt")
    out = {}
    rx = re.compile(r"^(.+?):\s+(https?://\S+)\s*$")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = rx.match(line.strip())
            if not m:
                continue
            label, url = m.group(1).strip(), m.group(2)
            mm = re.search(r"/countries/([a-z]{2})\.m3u", url)
            if not mm:
                mm = re.search(r"/subdivisions/([a-z]{2})-[a-z0-9]+\.m3u", url)
            if mm:
                out[label] = mm.group(1).lower()
    return out


def load_country_names():
    with open(os.path.join(DATA, "flags_es.json"), "r", encoding="utf-8-sig") as f:
        es = json.load(f)
    with open(os.path.join(DATA, "countries.json"), "r", encoding="utf-8-sig") as f:
        en = {c["code"].lower(): c["name"] for c in json.load(f)}
    names = {}
    for code in set(list(es.keys()) + list(en.keys())):
        names[code] = (es.get(code) or en.get(code) or code.upper()).strip()
    # alias para grupos sin ISO
    alias = {
        "international": "Internacional",
        "internacional": "Internacional",
        "world": "Internacional",
        "global": "Internacional",
        "arabia": "Arabia Saudita",
        "arab": "Arabia Saudita",
        "kurdistan": "Irak",
        "kurdish": "Irak",
        "basque": "Espana",
        "pais vasco": "Espana",
        "euskadi": "Espana",
        "catalonia": "Espana",
        "cataluna": "Espana",
        "galicia": "Espana",
        "andalucia": "Espana",
        "canarias": "Espana",
        "mayotte": "Francia",
        "reunion": "Francia",
        "reunion island": "Francia",
        "hong kong": "Hong Kong",
        "macau": "Macao",
        "macao": "Macao",
        "taiwan": "Taiwan",
        "kosovo": "Kosovo",
        "palestine": "Palestina",
        "west bank": "Palestina",
        "gaza": "Palestina",
        "vatican": "Ciudad del Vaticano",
        "vatican city": "Ciudad del Vaticano",
    }
    return names, alias


def load_working():
    path = os.path.join(DATA, "working.jsonl")
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if r.get("ok"):
                out.append(r)
    return out


def main():
    group_iso = load_group_iso()
    names, alias = load_country_names()
    working = load_working()
    if len(working) < 500:
        raise SystemExit(
            "Muy pocos streams validos (%d): se aborta para no publicar un catalogo vacio."
            % len(working))

    # Fallback: nombre de grupo -> ISO por nombre de pais (ingles/espanol).
    en_to_code = {}
    for code, nm in names.items():
        en_to_code[norm_key(nm)] = code
    for k, v in alias.items():
        en_to_code.setdefault(norm_key(k), None)

    merged = {}
    skipped_adult = 0
    skipped_noise = 0
    for it in working:
        raw_name = (it.get("name") or "").strip()
        group = (it.get("group") or "").strip() or "Internacional"
        if not raw_name:
            skipped_noise += 1
            continue
        if ADULT_RE.search(raw_name):
            skipped_adult += 1
            continue
        name = clean_name(raw_name)
        if not name:
            skipped_noise += 1
            continue
        iso = group_iso.get(group)
        if not iso:
            iso = en_to_code.get(norm_key(group))
        # Normalizaciones de codigos que iptv-org usa pero flagcdn no.
        if iso:
            iso = {"uk": "gb", "el": "gr"}.get(iso, iso)
        if iso in ("", None):
            iso = None
        key = (group.lower(), norm_key(name))
        score = resolution_score(raw_name, it["url"])
        cand = {
            "id": None,
            "nombre": name,
            "logo": (it.get("logo") or "").strip(),
            "categoria": infer_category(name),
            "pais": names.get(iso, "Internacional") if iso else "Internacional",
            "iso": iso,
            "grupo": group,
            "url": it["url"].strip(),
            "calidad": detect_height(raw_name, it["url"]),
            "_score": score,
            "_https": 1 if it["url"].startswith("https://") else 0,
        }
        prev = merged.get(key)
        if prev is None:
            merged[key] = cand
        else:
            if (cand["_score"], cand["_https"]) > (prev["_score"], prev["_https"]):
                merged[key] = cand

    # Orden estable: categoria, pais, nombre.
    def cat_rank(c):
        try:
            return CATEGORY_ORDER.index(c)
        except ValueError:
            return len(CATEGORY_ORDER)

    catalog = list(merged.values())
    catalog.sort(key=lambda c: (
        cat_rank(c["categoria"]), c["pais"].lower(), c["nombre"].lower(), c["url"]
    ))

    # IDs unicos y estables.
    used = {}
    for c in catalog:
        base = (c["iso"] + "_" if c["iso"] else "") + slugify(c["nombre"])
        base = slugify(base, "canal")
        cid = base
        if cid in used:
            cid = base + "_" + slugify(c["grupo"])
            if cid in used:
                n = 2
                while (base + "_" + str(n)) in used:
                    n += 1
                cid = base + "_" + str(n)
        used[cid] = True
        c["id"] = cid
        del c["_score"]
        del c["_https"]

    # Canal inicial: primer canal conocido que exista.
    preferred = [
        "telefe", "el trece", "america tv", "tv publica", "television publica",
        "cnn en espanol", "tn", "c5n", "fox sports", "espn", "discovery",
        "cartoon network", "mtv",
    ]
    canal_inicial = None
    by_name = {norm_key(c["nombre"]): c for c in catalog}
    for p in preferred:
        c = by_name.get(p)
        if c:
            canal_inicial = c["id"]
            break
    if not canal_inicial:
        for c in catalog:
            if c["iso"] == "ar":
                canal_inicial = c["id"]
                break
    if not canal_inicial and catalog:
        canal_inicial = catalog[0]["id"]

    # --- manifest.json ---
    canales = []
    for c in catalog:
        canales.append({
            "id": c["id"],
            "nombre": c["nombre"],
            "logo": c["logo"],
            "categoria": c["categoria"],
            "pais": c["pais"],
            "flag": (FLAG_BASE + c["iso"] + ".png") if c["iso"] else (FLAG_BASE + "un.png"),
        })
    manifest = {
        "id": PLUGIN_ID,
        "tag": PLUGIN_TAG,
        "nombre": PLUGIN_NAME,
        "version": PLUGIN_VERSION,
        "minContrato": 1,
        "maxContrato": 1,
        "clase": PLUGIN_CLASS,
        "sha256": "",
        "canalInicial": canal_inicial,
        "canales": canales,
    }
    with open(os.path.join(ROOT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")

    # --- catalog.json (fuente para el .java) ---
    plain = [{k: c[k] for k in ("id", "nombre", "logo", "categoria", "pais", "iso", "grupo", "url", "calidad")}
             for c in catalog]
    with open(os.path.join(DATA, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(plain, f, ensure_ascii=False, indent=1)
        f.write("\n")

    # --- MoaiIntCatalog.java (id, nombre, url en trozos) ---
    CHUNK = 280
    chunks = [plain[i:i + CHUNK] for i in range(0, len(plain), CHUNK)]
    lines = []
    lines.append("package com.infomak.moai.intl;")
    lines.append("")
    lines.append("import java.util.ArrayList;")
    lines.append("import java.util.HashMap;")
    lines.append("import java.util.List;")
    lines.append("import java.util.Map;")
    lines.append("")
    lines.append("/**")
    lines.append(" * Catalogo generado por scripts/build_catalog.py — NO editar a mano.")
    lines.append(" * Fuente: https://github.com/Romaxa55/world_ip_tv (streams validados).")
    lines.append(" */")
    lines.append("public final class MoaiIntCatalog {")
    lines.append("    private MoaiIntCatalog() {}")
    lines.append("")
    lines.append("    public static final int SIZE = %d;" % len(plain))
    lines.append("")
    lines.append("    public static class Entrada {")
    lines.append("        public final String id;")
    lines.append("        public final String nombre;")
    lines.append("        public final String url;")
    lines.append("        Entrada(String id, String nombre, String url) {")
    lines.append("            this.id = id; this.nombre = nombre; this.url = url;")
    lines.append("        }")
    lines.append("    }")
    lines.append("")
    for idx, chunk in enumerate(chunks):
        lines.append("    private static Object[][] chunk%d() {" % idx)
        lines.append("        return new Object[][] {")
        for c in chunk:
            lines.append("            { %s, %s, %s }," % (
                json.dumps(c["id"], ensure_ascii=True),
                json.dumps(c["nombre"], ensure_ascii=True),
                json.dumps(c["url"], ensure_ascii=True),
            ))
        lines.append("        };")
        lines.append("    }")
        lines.append("")
    lines.append("    private static List<Entrada> build() {")
    lines.append("        List<Entrada> list = new ArrayList<Entrada>(SIZE);")
    for idx in range(len(chunks)):
        lines.append("        add(list, chunk%d());" % idx)
    lines.append("        return list;")
    lines.append("    }")
    lines.append("")
    lines.append("    private static void add(List<Entrada> list, Object[][] data) {")
    lines.append("        for (Object[] row : data) {")
    lines.append("            list.add(new Entrada((String) row[0], (String) row[1], (String) row[2]));")
    lines.append("        }")
    lines.append("    }")
    lines.append("")
    lines.append("    private static final List<Entrada> ALL = build();")
    lines.append("    private static final Map<String, Entrada> BY_ID = new HashMap<String, Entrada>();")
    lines.append("    static {")
    lines.append("        for (Entrada e : ALL) { BY_ID.put(e.id, e); }")
    lines.append("    }")
    lines.append("")
    lines.append("    public static List<Entrada> all() { return ALL; }")
    lines.append("")
    lines.append("    public static Entrada byId(String id) { return BY_ID.get(id); }")
    lines.append("}")
    java_path = os.path.join(ROOT, "src", "plugin", "java", "com", "infomak", "moai", "intl", "MoaiIntCatalog.java")
    os.makedirs(os.path.dirname(java_path), exist_ok=True)
    with open(java_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    # --- resumen ---
    print("working: %d | unicos: %d | duplicados fusionados: %d | adultos: %d | sin nombre: %d"
          % (len(working), len(catalog), len(working) - len(catalog) - skipped_adult - skipped_noise,
             skipped_adult, skipped_noise))
    print("total canales: %d | canalInicial: %s" % (len(catalog), canal_inicial))
    from collections import Counter
    print("paises: %d | categorias: %s" % (
        len(set(c["pais"] for c in catalog)),
        dict(Counter(c["categoria"] for c in catalog).most_common())))
    print("top paises: %s" % dict(Counter(c["pais"] for c in catalog).most_common(15)))
    man_size = os.path.getsize(os.path.join(ROOT, "manifest.json"))
    print("manifest.json: %.1f KB | java: %.1f KB | chunks: %d"
          % (man_size / 1024.0, os.path.getsize(java_path) / 1024.0, len(chunks)))


if __name__ == "__main__":
    main()
