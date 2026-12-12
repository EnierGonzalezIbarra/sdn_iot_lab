"""Pruebas pytest de los contratos v0 (W0.2): cada contrato/examples/*.json
valida contra su esquema draft-07, openapi-controller.yaml parsea con sus
rutas y esquemas, y la herramienta tools/test_contracts.py (inventario MAC↔IP
y ejemplos) sigue en verde. Sin laboratorio ni hardware."""
import json
import os
import subprocess
import sys

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EJEMPLOS = ("flow", "alert", "ground_truth", "decision", "ofstats")


def _ruta(*partes: str) -> str:
    return os.path.join(ROOT, *partes)


@pytest.mark.parametrize("nombre", EJEMPLOS)
def test_ejemplo_valida_contra_su_esquema(nombre):
    jsonschema = pytest.importorskip("jsonschema")
    esquema = json.load(open(_ruta("contracts", f"{nombre}.schema.json")))
    ejemplo = json.load(open(_ruta("contracts", "examples", f"{nombre}.json")))
    jsonschema.Draft7Validator(esquema).validate(ejemplo)


def test_openapi_controller_parsea():
    doc = yaml.safe_load(open(_ruta("contracts", "openapi-controller.yaml")))
    assert str(doc["openapi"]).startswith("3.")
    for ruta in ("/mitigar", "/stats/ports", "/stats/flows"):
        assert ruta in doc["paths"], f"falta {ruta} en openapi-controller.yaml"
    for esquema in ("MitigacionRequest", "MitigacionResponse", "PortStats", "FlowEntry"):
        assert esquema in doc["components"]["schemas"], f"falta esquema {esquema}"


def test_herramienta_contratos_en_verde():
    """tools/test_contracts.py valida el inventario (MAC=02:00:00:00:00:<octeto>,
    IPs 10.20.0.0/24) y los ejemplos; debe seguir pasando con `make test-contracts`."""
    r = subprocess.run([sys.executable, _ruta("tools", "test_contracts.py")],
                       capture_output=True, text=True, cwd=ROOT, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "contratos OK" in r.stdout
