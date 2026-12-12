"""Correlación de alertas (A8): casos límite del módulo real.

Cubre los casos que pide la tarea A8 del plan: sentido invertido, ventana
límite y dos alertas por flujo, más sids desconocidos y alertas malformadas.
API real: `sensor/correlate.py:correlar(alertas, estado)` y `flush(estado)`.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sensor.correlate import SIDS, VENTANA_S, correlar, flush  # noqa: E402

SRC = "10.20.0.66"
SCAN = 1000001


def alerta(src: str, sid: int, ts: float) -> dict:
    return {"event_type": "alert", "src_ip": src,
            "alert": {"signature_id": sid}, "timestamp_epoch": ts}


def nuevo_estado() -> dict:
    return {"abiertos": {}, "reloj": 0.0}


def test_sids_del_catalogo():
    assert SIDS == {1000001: "escaneo", 1000002: "mqtt_flood",
                    1000003: "slowloris", 1000004: "arp_anomalo"}


def test_dos_alertas_por_flujo_un_solo_disparo():
    """Dos alertas del mismo flujo dentro de la ventana: un evento, dos alertas."""
    estado = nuevo_estado()
    evs = correlar([alerta(SRC, SCAN, 100.0)], estado)
    assert len(evs) == 1
    assert evs[0]["tipo"] == "evento_ataque"
    assert evs[0]["ataque"] == "escaneo"
    assert evs[0]["src_ip"] == SRC
    assert evs[0]["duracion_s"] == 0.0
    evs2 = correlar([alerta(SRC, SCAN, 101.0)], estado)
    assert evs2 == []  # la segunda solo actualiza la entrada abierta
    assert estado["abiertos"][(SRC, SCAN)]["alertas"] == 2


def test_sentido_invertido_el_reloj_no_recorre():
    """Alertas en orden inverso: el reloj queda en el máximo y no hay disparo extra."""
    estado = nuevo_estado()
    evs = correlar([alerta(SRC, SCAN, 200.0), alerta(SRC, SCAN, 100.0)], estado)
    assert len(evs) == 1
    assert estado["reloj"] == 200.0
    ab = estado["abiertos"][(SRC, SCAN)]
    assert ab["alertas"] == 2
    assert ab["ts_ultima"] == 200.0
    assert ab["ts_inicio"] == 200.0  # el disparo se emite con la primera alerta vista


def test_ventana_exacta_sigue_abierta_y_el_borde_dispara():
    """Brecha == VENTANA_S exacta: sigue abierta (la condición es >, no >=)."""
    estado = nuevo_estado()
    correlar([alerta(SRC, SCAN, 0.0)], estado)
    evs = correlar([alerta(SRC, SCAN, VENTANA_S)], estado)
    assert evs == []  # límite exacto: no expira
    assert estado["abiertos"][(SRC, SCAN)]["alertas"] == 2
    # más allá de la ventana: cierre silencioso y NUEVO disparo
    t = VENTANA_S * 2 + 0.001
    evs = correlar([alerta(SRC, SCAN, t)], estado)
    assert len(evs) == 1
    assert evs[0]["ts_inicio"] == t
    ab = estado["abiertos"][(SRC, SCAN)]
    assert ab["alertas"] == 1  # entrada nueva tras el cierre silencioso


def test_sids_distintos_del_mismo_origen_son_eventos_distintos():
    estado = nuevo_estado()
    evs = correlar([alerta(SRC, 1000001, 10.0), alerta(SRC, 1000002, 10.0)], estado)
    assert len(evs) == 2
    assert {e["ataque"] for e in evs} == {"escaneo", "mqtt_flood"}
    assert len(estado["abiertos"]) == 2


def test_sid_desconocido_se_ignora():
    estado = nuevo_estado()
    evs = correlar([alerta(SRC, 999999, 11.0)], estado)
    assert evs == []
    assert estado["abiertos"] == {}


def test_alertas_malformadas_no_rompen():
    estado = nuevo_estado()
    evs = correlar([{"event_type": "alert"}, {"src_ip": SRC}], estado)
    assert evs == []
    assert estado["abiertos"] == {}


def test_flush_libera_el_estado():
    estado = nuevo_estado()
    correlar([alerta(SRC, SCAN, 5.0)], estado)
    assert flush(estado) == []
    assert estado["abiertos"] == {}
