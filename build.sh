#!/usr/bin/env bash
# Compila plugin.dex y actualiza el sha256 de manifest.json (Linux/macOS).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"

pick_platform() {
    for dir in "$SDK"/platforms/*; do
        [ -e "$dir/android.jar" ] && echo "$dir"
    done | sort | tail -n 1
}
PLATFORM="$(pick_platform)"
BUILD_TOOLS="${ANDROID_BUILD_TOOLS:-$(ls -d "$SDK"/build-tools/* 2>/dev/null | sort | tail -n 1)}"
ANDROID_JAR="$PLATFORM/android.jar"
D8="$BUILD_TOOLS/d8"

if [ -z "$PLATFORM" ] || [ ! -x "$D8" ]; then
    echo "Falta el Android SDK (android.jar y build-tools/d8)." >&2
    exit 1
fi

echo ">> Limpiando build/"
rm -rf "$ROOT/build/contract" "$ROOT/build/plugin" "$ROOT/build/out"
mkdir -p "$ROOT/build/contract" "$ROOT/build/plugin" "$ROOT/build/out"

echo ">> Compilando stubs del contrato"
javac -encoding UTF-8 -source 8 -target 8 \
    -d "$ROOT/build/contract" \
    "$ROOT"/src/contract/java/com/infomak/moai/contract/*.java

echo ">> Compilando plugin (contra contrato + android.jar)"
javac -encoding UTF-8 -source 8 -target 8 \
    -cp "$ROOT/build/contract:$ANDROID_JAR" \
    -d "$ROOT/build/plugin" \
    "$ROOT"/src/plugin/java/com/infomak/moai/intl/*.java

( cd "$ROOT/build" && jar cf plugin.jar -C plugin . )
echo ">> Empaquetado: $(jar tf "$ROOT/build/plugin.jar" | wc -l) archivos"

echo ">> d8 -> dex"
"$D8" --min-api 21 \
    --lib "$ANDROID_JAR" \
    --classpath "$ROOT/build/contract" \
    --output "$ROOT/build/out" \
    "$ROOT/build/plugin.jar"

cp "$ROOT/build/out/classes.dex" "$ROOT/plugin.dex"
echo ">> plugin.dex: $(stat -c%s "$ROOT/plugin.dex" 2>/dev/null || stat -f%z "$ROOT/plugin.dex") bytes"
SHA256="$(sha256sum "$ROOT/plugin.dex" 2>/dev/null | cut -d' ' -f1 || shasum -a 256 "$ROOT/plugin.dex" | cut -d' ' -f1)"
echo ">> sha256: $SHA256"

echo ">> Actualizando sha256 de manifest.json"
python3 - "$ROOT" "$SHA256" <<'PYEOF'
import json, os, sys
root, sha256 = sys.argv[1], sys.argv[2]
path = os.path.join(root, "manifest.json")
with open(path, "r", encoding="utf-8") as f:
    m = json.load(f)
m["sha256"] = sha256
with open(path, "w", encoding="utf-8") as f:
    json.dump(m, f, ensure_ascii=False, indent=1)
    f.write("\n")
print(">> manifest.json actualizado (%d canales)." % len(m.get("canales", [])))
PYEOF
echo "OK"
