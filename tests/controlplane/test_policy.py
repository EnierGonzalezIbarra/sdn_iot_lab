"""Política de respuesta M0-M3 (A11): decisiones y guarda de inventario.

Probar las dos rutas reales:

- `sensor/policy.py` (v0): modos M0-M3; la guarda v0 es de rango (`10.20.*`)
  y la aplicación vía REST del controlador.
- `sensor/src/policy.py` (ruta planeada, shim): añade la guarda de propiedad
  de A11 — ninguna decisión actúa sobre un dispositivo fuera de
  `contracts/devices.yml`.

La REST del controlador (127.0.0.1:8081) se sustituye con monkeypatch: las
pruebas son herméticas y pasan sin red.
"""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sensor import policy as policy_v0  # noqa: E402
from sensor.src import policy as policy_shim  # noqa: E402


class _Respuesta:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return json.dumps(self._payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _fake_urlopen(payload, llamadas):
    def f(req, timeout=None):
        llamadas.append(req)
        return _Respuesta(payload)
    return f


@pytest.fixture
def rest(monkeypatch):
    """Sustituye urllib.request.urlopen por un registro de llamadas."""
    llamadas = []
    monkeypatch.setattr("urllib.request.urlopen",
                        _fake_urlopen({"ok": True}, llamadas))
    return llamadas


# ---- modos M0-M3 (sensor/policy.py v0) ----

def test_m0_observa_sin_aplicar_nada(rest):
    dec = policy_v0.decidir_y_aplicar({}, "M0", "10.20.0.11")
    assert dec == {"ok": True, "accion": "observar", "aplicada": False}
    assert rest == []  # M0 no toca la REST del controlador


@pytest.mark.parametrize("modo,accion", [("M1", "cuarentena"), ("M2", "tasa"),
                                         ("M3", "cuarentena")])
def test_m1_a_m3_aplican_su_accion(rest, modo, accion):
    dec = policy_v0.decidir_y_aplicar({}, modo, "10.20.0.66", timeout_s=30)
    assert dec["ok"] is True
    assert dec["accion"] == accion
    assert dec["aplicada"] is True
    assert dec["objetivo_ip"] == "10.20.0.66"
    assert dec["timeout_s"] == 30
    assert len(rest) == 1  # una sola llamada a /mitigar


@pytest.mark.parametrize("modo", ["M0", "M1", "M2", "M3"])
def test_objetivo_fuera_de_rango_no_decide(modo):
    dec = policy_v0.decidir_y_aplicar({}, modo, "8.8.8.8")
    assert dec["ok"] is False
    assert dec["accion"] == "ninguna"
    assert dec["motivo"] == "objetivo fuera de rango"


def test_fallo_de_rest_queda_registrado(monkeypatch):
    def _falla(req, timeout=None):
        raise OSError("controlador caído")
    monkeypatch.setattr("urllib.request.urlopen", _falla)
    dec = policy_v0.decidir_y_aplicar({}, "M1", "10.20.0.66")
    assert dec["ok"] is False
    assert dec["accion"] == "cuarentena"
    assert "error" in dec


def test_guardar_decision_escribe_jsonl(tmp_path):
    ruta = tmp_path / "decisions.jsonl"
    policy_v0.guardar_decision({"ok": True, "accion": "observar"}, str(ruta))
    policy_v0.guardar_decision({"ok": True, "accion": "tasa"}, str(ruta))
    filas = [json.loads(l) for l in ruta.read_text().splitlines()]
    assert filas == [{"ok": True, "accion": "observar"},
                     {"ok": True, "accion": "tasa"}]


# ---- guarda de propiedad A11 (sensor/src/policy.py) ----

def test_ninguna_decision_sobre_dispositivos_fuera_de_devices_y(rest):
    # 10.20.9.9 está DENTRO del rango pero NO en el inventario: la v0 lo
    # aceptaría (guarda solo de prefijo); la ruta planeada debe rechazarlo.
    fuera = "10.20.9.9"
    assert fuera.startswith(policy_v0.RANGO_LAB)
    assert fuera not in policy_shim.inventario_ips()
    dec = policy_shim.decidir_y_aplicar({}, "M1", fuera)
    assert dec["ok"] is False
    assert dec["accion"] == "ninguna"
    assert dec["motivo"] == "dispositivo fuera de devices.yml"
    assert rest == []  # no se llegó a llamar a la REST


def test_inventario_coincide_con_contracts_y(rest):
    """Propiedad A11: toda IP de devices.yml es decidible; ninguna otra."""
    pytest.importorskip("yaml")
    import yaml
    with open(os.path.join(ROOT, "contracts", "devices.yml"), encoding="utf-8") as f:
        inv = yaml.safe_load(f)
    ips = {d["ip"] for d in inv["dispositivos"]}
    ips.update(item["ip"] for item in inv["infra"].values())
    inventario = policy_shim.inventario_ips()
    assert ips <= inventario
    # un dispositivo inventado dentro del rango no está en el inventario
    assert "10.20.9.9" not in inventario
    # con IP del inventario, M1 sí aplica (REST falsa)
    dec = policy_shim.decidir_y_aplicar({}, "M1", inv["dispositivos"][0]["ip"])
    assert dec["ok"] is True and dec["accion"] == "cuarentena"
