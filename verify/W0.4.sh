#!/usr/bin/env bash
# verify W0.4: compuerta de fuente — compuertas de fuente y tarjetas (46 ids).
# Sin hardware: solo existencia, parseo y aserciones puras. La medición va en [HOST-ONLY].
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
echo "verify W0.4: comprobación de fuente (v0 demo; sin hardware)"
PY=python3
if [ -x "$ROOT/.venv/bin/python" ]; then PY="$ROOT/.venv/bin/python"; fi
PYTHONDONTWRITEBYTECODE=1 "$PY" - <<'PY'
import ast
import importlib.util
import json
import os
import sys

ROOT = os.getcwd()
fallos = []
notas = []


def existe(p):
    return os.path.exists(os.path.join(ROOT, p))


def req(p):
    if not existe(p):
        fallos.append("falta " + p)


def py(p, obligatorio=True):
    if not existe(p):
        if obligatorio:
            fallos.append("falta " + p)
        return None
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            return ast.parse(f.read(), filename=p)
    except (SyntaxError, UnicodeDecodeError) as e:
        fallos.append(f"{p}: no parsea ({e})")
        return None


def texto(p):
    req(p)
    if not existe(p):
        return ""
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def yamlp(p):
    req(p)
    if not existe(p):
        return
    try:
        import yaml
    except ImportError:
        notas.append("pyyaml no disponible: se omite el parseo YAML")
        return
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            yaml.safe_load(f)
    except Exception as e:
        fallos.append(f"{p}: YAML no parsea ({e})")


def jsonp(p):
    req(p)
    if not existe(p):
        return
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            json.load(f)
    except Exception as e:
        fallos.append(f"{p}: JSON no parsea ({e})")


def modulo_opcional(p):
    """Para eval/ y paper/: si otro agente aún no lo creó, se omite sin fallar."""
    if not existe(p):
        notas.append(p + " pendiente (lo crea otro agente); se omite")
        return None
    arbol = py(p)
    try:
        nombre = "opc_" + p.replace("/", "_").replace(".", "_")
        spec = importlib.util.spec_from_file_location(nombre, os.path.join(ROOT, p))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        propias = [v for v in vars(mod).values()
                   if callable(v) and getattr(v, "__module__", None) == mod.__name__]
        if not propias:
            fallos.append(p + ": no expone ninguna funcion propia")
        return mod
    except Exception as e:
        notas.append(f"{p}: no importable aqui ({e}); solo se valido el parseo")
        return None
IDS = ["W0.1", "W0.2", "W0.3", "W0.4", "W0.5", "A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "A11", "A12", "A13", "A14", "B0", "B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9", "B10", "B11", "C0", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9a", "C9b", "S7", "S8", "V1", "V2"]
PY_FILES = ["tools/test_contracts.py"]
YAML_FILES = []
JSON_FILES = []
DIR_FILES = ["Makefile", "verify/X1.sh", "verify/X2.sh", "verify/README.md"]

for _p in PY_FILES:
    py(_p)
for _p in YAML_FILES:
    yamlp(_p)
for _p in JSON_FILES:
    jsonp(_p)
for _p in DIR_FILES:
    req(_p)
_t = texto("Makefile")
if "verify: ; bash verify/$(WP).sh" not in _t:
    fallos.append("Makefile: falta la cadena 'verify: ; bash verify/$(WP).sh'")

# W0.4: una tarjeta y una compuerta por id, con las dos marcas obligatorias.
import glob
for _i in IDS:
    req("wp/" + _i + ".yml")
    req("verify/" + _i + ".sh")
    if existe("verify/" + _i + ".sh"):
        _s = texto("verify/" + _i + ".sh")
        if "set -euo pipefail" not in _s:
            fallos.append("verify/" + _i + ".sh: falta set -euo pipefail")
        if "verificacion en host PENDIENTE" not in _s:
            fallos.append("verify/" + _i + ".sh: falta el aviso de host pendiente")
for _p in glob.glob("wp/*.yml") + glob.glob("verify/*.sh"):
    if not os.path.getsize(os.path.join(ROOT, _p)):
        fallos.append(_p + ": vacío")

for _n in sorted(set(notas)):
    print("  nota: " + _n)
if fallos:
    print("verify W0.4: FUENTE NO OK -> " + "; ".join(fallos))
    sys.exit(1)
print("verify W0.4: fuente OK (solo estático)")
PY
printf '[HOST-ONLY] %s\n' 'make verify WP=W0.4'
printf '[HOST-ONLY] %s\n' 'for id en $(listado); do make verify WP=$$id || exit 1; done'
printf '[HOST-ONLY] %s\n' 'make bench T=T00   # estabilidad de las 46 compuertas, 10 repeticiones'
echo "verify W0.4: fuente OK; verificacion en host PENDIENTE"
