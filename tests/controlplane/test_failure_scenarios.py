"""Escenarios de fallo (A12/T14): el plano de control puede caer sin perder las
reglas instaladas.

Aserción estática de que `infra/lab.sh` fija `fail_mode=secure` en br0: el modo
por defecto purga la tabla de flujos al perder la conexión al controlador, y el
plan (H1 de T14) exige que las cuarentenas sobrevivan. La medición real
(caída del controlador y latencia) es [HOST-ONLY] (T14); aquí solo se fija la
configuración fuente.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAB_SH = os.path.join(ROOT, "infra", "lab.sh")


def _texto() -> str:
    with open(LAB_SH, encoding="utf-8") as f:
        return f.read()


def test_lab_sh_usa_fail_mode_secure():
    texto = _texto()
    assert "fail_mode=secure" in texto
    assert re.search(r"ovsc set Bridge br0 fail_mode=secure", texto)


def test_lab_sh_no_usa_modos_que_purgan_la_tabla():
    texto = _texto()
    assert "fail_mode=standalone" not in texto
    assert "fail_mode=warn" not in texto


def test_controlador_unico_y_evento_registrado():
    """br0 apunta a un solo controlador TCP; la regla de fail_mode cita T14."""
    texto = _texto()
    assert "ovsc set-controller br0 tcp:127.0.0.1:6653" in texto
    assert "T14" in texto  # el porqué queda documentado en el propio script
