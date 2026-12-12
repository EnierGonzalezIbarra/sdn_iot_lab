"""Pruebas del FakeController contra el contrato OpenAPI
(contracts/openapi-controller.yaml) y del generador de fixtures sintéticas
contra contracts/*.schema.json. Sin sockets, sin laboratorio, determinista."""
import json
import os
import sys

import pytest
import yaml

AQUI = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "fixtures"))

from fake_controller import FakeController  # noqa: E402
import generar_fixtures  # noqa: E402

jsonschema = pytest.importorskip("jsonschema", reason="jsonschema no instalado")


def _validadores_openapi():
    doc = yaml.safe_load(open(os.path.join(ROOT, "contracts", "openapi-controller.yaml")))
    esquemas = doc["components"]["schemas"]
    return {n: jsonschema.Draft7Validator(esquemas[n]) for n in
            ("MitigacionRequest", "MitigacionResponse", "PortStats", "FlowEntry")}


VALIDADORES = _validadores_openapi()


def _validar(nombre, dato):
    VALIDADORES[nombre].validate(dato)


# ---------- /mitigar ----------
@pytest.mark.parametrize("req", [
    {"accion": "cuarentena", "objetivo_ip": "10.20.0.66", "timeout_s": 60},
    {"accion": "bloqueo", "objetivo_ip": "10.20.0.66"},
    {"accion": "tasa", "objetivo_ip": "10.20.0.66", "paquetes_por_segundo": 100},
    {"accion": "redireccion", "objetivo_ip": "10.20.0.66", "honeypot_mac": "02:00:00:00:00:c9"},
    {"accion": "restablecer", "objetivo_ip": "10.20.0.66"},
])
def test_mitigar_cumple_contrato(req):
    _validar("MitigacionRequest", req)
    resp = FakeController().mitigar(dict(req))
    _validar("MitigacionResponse", resp)
    assert resp["ok"] is True


def test_mitigar_rechaza_fuera_de_rango():
    resp = FakeController().mitigar({"accion": "cuarentena", "objetivo_ip": "8.8.8.8"})
    _validar("MitigacionResponse", resp)
    assert resp["ok"] is False and "rango" in resp["error"]


def test_mitigar_rechaza_accion_desconocida():
    resp = FakeController().mitigar({"accion": "borrar_todo", "objetivo_ip": "10.20.0.66"})
    _validar("MitigacionResponse", resp)
    assert resp["ok"] is False


# ---------- /stats/ports ----------
def test_stats_ports_cumple_contrato():
    _validar("PortStats", FakeController().stats_ports())


# ---------- /stats/flows y caducidad ----------
def test_stats_flows_cumple_contrato_y_caduca():
    reloj = [1000.0]
    fc = FakeController(reloj=lambda: reloj[0])
    fc.mitigar({"accion": "cuarentena", "objetivo_ip": "10.20.0.66", "timeout_s": 30})
    flujos = fc.stats_flows()
    assert flujos, "la cuarentena debe quedar instalada"
    for f in flujos:
        _validar("FlowEntry", f)
    reloj[0] += 31  # se cumple el hard_timeout
    assert fc.stats_flows() == [], "la regla debe caducar por timeout"


def test_vecino_intacto_tras_mitigar():
    fc = FakeController()
    fc.mitigar({"accion": "cuarentena", "objetivo_ip": "10.20.0.66", "timeout_s": 60})
    objetivos = {v for f in fc.stats_flows()
                 for v in (f["partido"].get("ipv4_src"), f["partido"].get("ipv4_dst")) if v}
    assert objetivos == {"10.20.0.66"}, "ninguna regla debe tocar a otro dispositivo"


def test_restablecer_deja_sin_reglas():
    fc = FakeController()
    fc.mitigar({"accion": "cuarentena", "objetivo_ip": "10.20.0.66", "timeout_s": 60})
    fc.mitigar({"accion": "restablecer", "objetivo_ip": "10.20.0.66"})
    assert fc.stats_flows() == []


# ---------- generador de fixtures sintéticas ----------
def test_fixture_generator_valida_contra_los_esquemas(tmp_path):
    # nombre de fixture -> (esquema, "lista de filas" o "documento único")
    contratos = {
        "eve.json": ("alert", "filas"),
        "flows.json": ("flow", "filas"),
        "ofstats.json": ("ofstats", "documento"),
        "decisiones.jsonl": ("decision", "filas"),
        "ground_truth.jsonl": ("ground_truth", "filas"),
    }
    rutas = generar_fixtures.generar(str(tmp_path))
    assert set(rutas) == set(contratos)
    for nombre, (esquema, modo) in contratos.items():
        draft = json.load(open(os.path.join(ROOT, "contracts", f"{esquema}.schema.json")))
        validador = jsonschema.Draft7Validator(draft)
        contenido = open(rutas[nombre]).read()
        if modo == "filas":
            datos = [json.loads(l) for l in contenido.splitlines() if l.strip()] \
                if nombre.endswith(".jsonl") else json.loads(contenido)
        else:
            datos = [json.loads(contenido)]
        assert datos, f"{nombre}: fixture vacía"
        for fila in datos:
            validador.validate(fila)


def test_fixture_generator_es_determinista(tmp_path):
    a = generar_fixtures.generar(str(tmp_path / "a"))
    b = generar_fixtures.generar(str(tmp_path / "b"))
    for nombre in a:
        assert open(a[nombre]).read() == open(b[nombre]).read(), nombre
