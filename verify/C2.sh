#!/usr/bin/env bash
# verify C2: compuerta de fuente — catálogo y guarda de ataques v0.
# Sin hardware: solo existencia, parseo y aserciones puras. La medición va en [HOST-ONLY].
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
echo "verify C2: comprobación de fuente (v0 demo; sin hardware)"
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
PY_FILES = ["attacks/attacks.py", "attacks/run.py", "bench/tests/T12.py"]
YAML_FILES = ["contracts/devices.yml"]
JSON_FILES = []
DIR_FILES = ["contracts/devices.yml"]

for _p in PY_FILES:
    py(_p)
for _p in YAML_FILES:
    yamlp(_p)
for _p in JSON_FILES:
    jsonp(_p)
for _p in DIR_FILES:
    req(_p)
_t = texto("attacks/attacks.py")
if "escaneo" not in _t:
    fallos.append("attacks/attacks.py: falta la cadena 'escaneo'")
if "mqtt_flood" not in _t:
    fallos.append("attacks/attacks.py: falta la cadena 'mqtt_flood'")
if "slowloris" not in _t:
    fallos.append("attacks/attacks.py: falta la cadena 'slowloris'")
if "reducida" not in _t or "lenta" not in _t:
    fallos.append("attacks/attacks.py: faltan las variantes 'reducida'/'lenta'")

# Guarda del ejecutor de ataques (C2): rango y tasa, sin red.
sys.path.insert(0, os.path.join(ROOT, "attacks"))
try:
    import run as atk_run
    assert atk_run.validar_objetivo("10.20.0.66") == "10.20.0.66"
    for mal in ("10.21.0.1", "8.8.8.8", "no-es-ip"):
        try:
            atk_run.validar_objetivo(mal)
            fallos.append("guarda acepto objetivo fuera de rango: " + mal)
        except atk_run.ObjetivoFueraDeRango:
            pass
    assert atk_run.validar_tasa(9999) == 5000
    assert atk_run.validar_tasa(0) == 1
    fila = atk_run.fila_ground_truth("escaneo", "default", "10.20.0.66", 1.0, 2.0, {"n": 3})
    assert fila["ataque"] == "escaneo" and fila["objetivo_ip"] == "10.20.0.66" and fila["n"] == 3
except ImportError as e:
    fallos.append("no se pudo importar attacks/run.py: " + str(e))

for _n in sorted(set(notas)):
    print("  nota: " + _n)
if fallos:
    print("verify C2: FUENTE NO OK -> " + "; ".join(fallos))
    sys.exit(1)
print("verify C2: fuente OK (solo estático)")
PY
printf '[HOST-ONLY] %s\n' 'make verify WP=C2'
printf '[HOST-ONLY] %s\n' 'make bench T=T12'
printf '[HOST-ONLY] %s\n' 'sudo -E infra/lab.sh egress-check'
printf '[HOST-ONLY] %s\n' 'make panic'
echo "verify C2: fuente OK; verificacion en host PENDIENTE"
