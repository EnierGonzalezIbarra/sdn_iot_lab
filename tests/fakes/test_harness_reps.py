"""Pruebas del arnés sin laboratorio (W0.5): la regla de las 10 repeticiones
(9 válidas se rechazan), el marcaje real=false cuando el módulo declara MOCKS
y la negativa a correr con PUBLISH=1 usando simuladores. Todo con monkeypatch:
no se tocan el laboratorio, los leases ni evidence/."""
import importlib
import os
import sys

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(AQUI))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import bench.lib.harness as harness  # noqa: E402


class _CtxStub:
    """Ctx de prueba: misma interfaz que usa correr(), sin disco ni lease real."""
    creados: list = []

    def __init__(self, prueba, demo, repeticiones=10):
        self.prueba, self.demo, self.repeticiones = prueba, demo, repeticiones
        self.errores, self.mocks, self.rep = [], [], 0
        self.dir = "sin-directorio"
        self.lease_called = False
        _CtxStub.creados.append(self)

    def lease(self):
        self.lease_called = True

    def release_lease(self):
        pass

    def start_rep(self, k):
        self.rep = k

    def end_rep(self, estado="ok"):
        pass

    def cerrar(self, veredictos=None):
        return {}


class _Modulo:
    """Módulo de prueba bench.tests.<prueba>: run() falla las primeras
    `fallos` llamadas (fallos conservados, como exige el arnés)."""
    USA_LABORATORIO = False

    def __init__(self, fallos=0, mocks=None):
        self.fallos, self.llamadas = fallos, 0
        if mocks:
            self.MOCKS = list(mocks)

    def run(self, ctx):
        self.llamadas += 1
        if self.llamadas <= self.fallos:
            raise RuntimeError("fallo simulado")


@pytest.fixture
def arnes(monkeypatch):
    """correr() con Ctx sustituto y módulo falso registrado en sys.modules."""
    monkeypatch.setattr(harness, "Ctx", _CtxStub)
    _CtxStub.creados = []

    def _correr(prueba="TFAC", fallos=0, mocks=None, demo=False):
        mod = _Modulo(fallos, mocks)
        monkeypatch.setitem(sys.modules, f"bench.tests.{prueba}", mod)
        return harness.correr(prueba, demo), mod

    return _correr


def test_diez_repeticiones_validas_se_aceptan(arnes):
    ok, mod = arnes(fallos=0)
    assert ok is True and mod.llamadas == 10


def test_nueve_repeticiones_validas_se_rechazan(arnes):
    # 3 fallos consumes los 12 intentos máximos (10+2): quedan 9 válidas -> rechazo
    ok, mod = arnes(fallos=3)
    assert ok is False and mod.llamadas == 12


def test_fallos_transitorios_no_impiden_las_diez_validas(arnes):
    ok, mod = arnes(fallos=2)  # 2 fallos + 10 válidas dentro de los 12 intentos
    assert ok is True and mod.llamadas == 12


def test_mocks_quedan_registrados_en_el_ctx(arnes):
    ok, _ = arnes(mocks=["FakeController"])
    assert ok is True
    assert _CtxStub.creados[0].mocks == ["FakeController"]


def test_publish_con_mocks_rechaza_antes_de_tocar_el_laboratorio(monkeypatch, arnes):
    monkeypatch.setenv("PUBLISH", "1")
    with pytest.raises(SystemExit) as e:
        arnes(mocks=["FakeController"])
    assert e.value.code == 1
    assert _CtxStub.creados == [], "no debe crearse Ctx ni tomar el lease"


def test_publish_sin_mocks_permitido(monkeypatch, arnes):
    monkeypatch.setenv("PUBLISH", "1")
    ok, _ = arnes(mocks=None)
    assert ok is True


def test_main_rechaza_con_mocks(monkeypatch, arnes):
    monkeypatch.setenv("PUBLISH", "1")
    monkeypatch.setitem(sys.modules, "bench.tests.TFAC", _Modulo(mocks=["FakeController"]))
    monkeypatch.setattr(sys, "argv", ["harness", "TFAC"])
    with pytest.raises(SystemExit) as e:
        harness.main()
    assert e.value.code == 1


def test_metrica_marca_real_según_mocks(monkeypatch, tmp_path):
    """Ctx.metrica no hardcodea real=true: con mocks usados, real=false."""
    monkeypatch.setattr(harness, "ROOT", str(tmp_path))
    os.makedirs(tmp_path / "bench" / "plans")
    os.makedirs(tmp_path / "bench" / "tests")
    (tmp_path / "bench" / "plans" / "T99.yml").write_text(
        "prueba: T99\ntareas: [prueba]\nprotocolo: {repeticiones: 10}\n")
    (tmp_path / "bench" / "demo_profile.json").write_text("{}")
    ctx = harness.Ctx("T99", demo=False)
    ctx.start_rep(1)
    ctx.metrica("sin_mock", 1.0, "u")
    assert ctx.rows[-1]["real"] == "true"
    ctx.mocks = ["FakeController"]
    ctx.metrica("con_mock", 2.0, "u")
    assert ctx.rows[-1]["real"] == "false"
