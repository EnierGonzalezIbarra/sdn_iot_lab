#!/usr/bin/env bash
# verify A2: compuerta de fuente — OVS, espejo y controlador os-ken.
# Sin hardware: solo existencia, parseo y aserciones puras. La medición va en [HOST-ONLY].
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
echo "verify A2: comprobación de fuente (v0 demo; sin hardware)"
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
PY_FILES = ["infra/gen_devices.py", "controller/run.py", "controller/controller.py"]
YAML_FILES = ["infra/docker-compose.yml"]
JSON_FILES = []
DIR_FILES = ["infra/lab.sh", "infra/docker-compose.yml", "controller/Dockerfile"]

for _p in PY_FILES:
    py(_p)
for _p in YAML_FILES:
    yamlp(_p)
for _p in JSON_FILES:
    jsonp(_p)
for _p in DIR_FILES:
    req(_p)
_t = texto("infra/lab.sh")
if "fail_mode=secure" not in _t:
    fallos.append("infra/lab.sh: falta la cadena 'fail_mode=secure'")
if "mirhost" not in _t:
    fallos.append("infra/lab.sh: falta la cadena 'mirhost'")
_t = texto("controller/run.py")
if "AppManager" not in _t:
    fallos.append("controller/run.py: falta la cadena 'AppManager'")
_t2 = texto("infra/lab.sh")
if "6653" not in _t2:
    fallos.append("infra/lab.sh: falta la cadena '6653' (puerto del controlador)")

for _n in sorted(set(notas)):
    print("  nota: " + _n)
if fallos:
    print("verify A2: FUENTE NO OK -> " + "; ".join(fallos))
    sys.exit(1)
print("verify A2: fuente OK (solo estático)")
PY
printf '[HOST-ONLY] %s\n' 'make verify WP=A2'
printf '[HOST-ONLY] %s\n' 'sudo infra/lab.sh status'
printf '[HOST-ONLY] %s\n' 'make bench T=T01'
printf '[HOST-ONLY] %s\n' 'make bench T=T03'
echo "verify A2: fuente OK; verificacion en host PENDIENTE"
