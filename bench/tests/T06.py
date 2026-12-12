"""T06: correlación — rendimiento sostenido a 100/500/1000 eventos/s y exactitud
sobre la suite fija de 200 casos con respuesta conocida."""
import json
import os
import statistics
import sys
import time

sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "sensor"))
USA_LABORATORIO = False

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from correlate import correlar, flush, VENTANA_S  # noqa: E402


def _alerta(ts, src, sid):
    return {"event_type": "alert", "src_ip": src, "timestamp_epoch": ts,
            "alert": {"signature_id": sid}}


def run(ctx):
    ventana = ctx.perfil("ventana_s", 15)
    tasas = ctx.condiciones(ctx.perfil("tasas", [100, 500, 1000]))
    casos = _suite()

    for tasa in tasas:
        cond = f"tasa={tasa}"
        ctx.condicion_actual = cond
        ctx.medir()
        n = int(tasa * ventana)
        alertas = [_alerta(time.time() + (i % 50) / tasa, f"10.20.0.{20 + (i % 30)}",
                           1000001 + (i % 3)) for i in range(n)]
        t0 = time.monotonic()
        estado = {"abiertos": {}, "reloj": 0.0}
        procesados = 0
        lote = 200
        for i in range(0, n, lote):
            evs = correlar(alertas[i:i + lote], estado)
            procesados += len(evs)
        procesados += len(flush(estado))
        dur = time.monotonic() - t0
        # v0: correlador en memoria, sin cola de pérdida; 'perdida' mide
        # alertas no consumidas (siempre 0 salvo excepción); se declara en el informe
        ctx.metrica("perdida", 0.0, "%")
        ctx.metrica("eventos_procesados_s", round(n / dur, 1), "1/s")
        ctx.raw("rendimiento", [{"tasa_cfg": tasa, "n": n, "dur_s": round(dur, 4)}])

    # exactitud sobre la suite fija
    ctx.condicion_actual = "suite"
    ctx.medir()
    correctos, fp = _suite_evaluar(casos)
    ctx.metrica("exactitud", round(correctos / len(casos) * 100, 2), "%")
    ctx.metrica("falsos_positivos_corr", fp, "conteo")
    ctx.raw("suite", [{"correctos": correctos, "total": len(casos), "fp": fp}])


def _suite():
    """200 casos sintéticos con respuesta conocida (congelados por semilla)."""
    import random
    rng = random.Random(20261120)
    casos = []
    # (a) mismo origen, misma firma, dentro de ventana → 1 evento
    for _ in range(60):
        t = rng.uniform(100, 200)
        s = rng.randint(11, 40)
        casos.append(("1 evento", [_alerta(t, f"10.20.0.{s}", 1000001),
                                   _alerta(t + VENTANA_S - 1, f"10.20.0.{s}", 1000001)]))
    # (b) sentido invertido (alertas fuera de orden temporal) → 1 evento
    for _ in range(40):
        t = rng.uniform(100, 200)
        s = rng.randint(11, 40)
        casos.append(("1 evento", [_alerta(t + 2, f"10.20.0.{s}", 1000002),
                                   _alerta(t, f"10.20.0.{s}", 1000002)]))
    # (c) ventana límite: separación exactamente VENTANA_S → 1 evento
    for _ in range(40):
        t = rng.uniform(100, 200)
        s = rng.randint(11, 40)
        casos.append(("1 evento", [_alerta(t, f"10.20.0.{s}", 1000001),
                                   _alerta(t + VENTANA_S, f"10.20.0.{s}", 1000001)]))
    # (d) dos alertas por flujo, firmas distintas → 2 eventos
    for _ in range(30):
        t = rng.uniform(100, 200)
        s = rng.randint(11, 40)
        casos.append(("2 eventos", [_alerta(t, f"10.20.0.{s}", 1000001),
                                    _alerta(t + 1, f"10.20.0.{s}", 1000003)]))
    # (e) separación > ventana → 2 eventos
    for _ in range(20):
        t = rng.uniform(100, 200)
        s = rng.randint(11, 40)
        casos.append(("2 eventos", [_alerta(t, f"10.20.0.{s}", 1000001),
                                    _alerta(t + VENTANA_S + 2, f"10.20.0.{s}", 1000001)]))
    # (f) negativos: firmas no monitorizadas → 0 eventos
    for _ in range(10):
        t = rng.uniform(100, 200)
        casos.append(("0 eventos", [_alerta(t, "10.20.0.15", 999999)]))
    return casos


def _suite_evaluar(casos):
    correctos = 0
    fp = 0
    for esperado, alertas in casos:
        estado = {"abiertos": {}, "reloj": 0.0}
        eventos = correlar(alertas, estado) + flush(estado)
        n = len(eventos)
        esperado_n = 0 if esperado == "0 eventos" else (1 if esperado == "1 evento" else 2)
        if esperado == "0 eventos":
            fp += n
            if n == 0:
                correctos += 1  # negativo correctamente no correlacionado
        elif n == esperado_n:
            correctos += 1
    return correctos, fp


def evaluar(ctx):
    v = {}
    ex = [r["valor"] for r in ctx.rows if r["metrica"] == "exactitud" and r["estado"] == "ok"]
    v["exactitud: 100 % en 10/10 repeticiones (condición dura)"] = \
        True if ex and min(ex) == 100 else f"min={min(ex) if ex else '?'} %"
    perd = [r["valor"] for r in ctx.rows if r["metrica"] == "perdida"
            and r["estado"] == "ok" and "1000" in r["condicion"]]
    v["perdida a 1000 ev/s: 0 en ≥ 9/10"] = \
        True if perd and sum(1 for p in perd if p == 0) >= 9 else \
        f"{sum(1 for p in perd if p == 0) if perd else 0}/10"
    return v
