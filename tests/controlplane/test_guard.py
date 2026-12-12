"""Guarda del ejecutor de ataques (C2/A12): rango 10.20.0.0/24 y tope 5000 pps.

Usa la misma API que `verify/C2.sh`: `validar_objetivo`, `validar_tasa` y
`ObjetivoFueraDeRango` de `attacks/run.py`. Prueba pura, sin red.
"""
import importlib.util
import ipaddress
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _cargar_guarda():
    ruta = os.path.join(ROOT, "attacks", "run.py")
    spec = importlib.util.spec_from_file_location("guarda_ataques_cp", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


guard = _cargar_guarda()


def test_rango_y_tope_son_los_del_plan():
    assert guard.RANGO_LAB == ipaddress.ip_network("10.20.0.0/24")
    assert guard.TASA_MAX_PPS == 5000


@pytest.mark.parametrize("ip", ["10.20.0.0", "10.20.0.11", "10.20.0.66",
                                "10.20.0.200", "10.20.0.255"])
def test_dentro_del_rango_pasa(ip):
    assert guard.validar_objetivo(ip) == ip


@pytest.mark.parametrize("ip", ["10.21.0.1", "8.8.8.8", "192.168.0.1",
                                "172.16.0.1", "no-es-ip", ""])
def test_fuera_del_rango_aborta(ip):
    with pytest.raises(guard.ObjetivoFueraDeRango):
        guard.validar_objetivo(ip)


def test_tasa_se_limita_al_maximo_del_laboratorio():
    assert guard.validar_tasa(9999) == 5000
    assert guard.validar_tasa(5000) == 5000
    assert guard.validar_tasa(150) == 150
    assert guard.validar_tasa(0) == 1
    assert guard.validar_tasa(-5) == 1


def test_fila_ground_truth_lleva_los_campos_del_contrato():
    fila = guard.fila_ground_truth("escaneo", "default", "10.20.0.66",
                                   1.0, 2.0, {"paquetes": 3})
    assert fila["ts_inicio"] == 1.0
    assert fila["ts_fin"] == 2.0
    assert fila["ataque"] == "escaneo"
    assert fila["variante"] == "default"
    assert fila["objetivo_ip"] == "10.20.0.66"
    assert fila["paquetes"] == 3
