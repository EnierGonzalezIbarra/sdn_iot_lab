"""Correlación de alertas (tarea A8): agrupa alertas por origen dentro de una
ventana y produce eventos de ataque. Casos cubiertos en las pruebas: sentido
invertido, ventana límite y dos alertas por flujo.

Diseño v1: cada evento se EMITE como disparador en cuanto llega su primer
alerta (la respuesta no puede esperar al cierre); las alertas siguientes solo
actualizan la entrada abierta, y el cierre por ventana es silencioso (elimina
la entrada, permitiendo un nuevo disparo tras el silencio). El reloj es el del
propio flujo de eventos, de modo que T06 con marcas sintéticas es determinista;
en modo en vivo el sensor avanza el reloj con time.time() en cada iteración."""
import time

SIDS = {
    1000001: "escaneo",
    1000002: "mqtt_flood",
    1000003: "slowloris",
    1000004: "arp_anomalo",
}

VENTANA_S = 5.0


def correlar(alertas: list[dict], estado: dict | None = None) -> list[dict]:
    """Alertas nuevas (dicts EVE) -> eventos disparadores (uno por apertura)."""
    estado = estado if estado is not None else {"abiertos": {}, "reloj": 0.0}
    eventos = []
    for a in alertas:
        try:
            sid = int(a.get("alert", {}).get("signature_id", 0))
            src = a.get("src_ip", "?")
            ts = float(a.get("timestamp_epoch", a.get("timestamp", 0)))
        except Exception:
            continue
        if sid not in SIDS:
            continue
        estado["reloj"] = max(float(estado.get("reloj", 0.0)), ts)
        clave = (src, sid)
        ab = estado["abiertos"].get(clave)
        if ab is not None and estado["reloj"] - ab["ts_ultima"] > VENTANA_S:
            del estado["abiertos"][clave]  # expiró: cierre silencioso
            ab = None
        if ab is None:
            ab = {"src_ip": src, "ataque": SIDS[sid], "sid": sid,
                  "ts_inicio": ts, "ts_ultima": ts, "alertas": 1}
            estado["abiertos"][clave] = ab
            eventos.append(_cerrar(ab))  # disparador inmediato
        else:
            ab["ts_ultima"] = max(ab["ts_ultima"], ts)
            ab["alertas"] += 1
    return eventos


def flush(estado: dict) -> list[dict]:
    """Compatibilidad: el cierre ya no emite eventos; libera el estado."""
    estado["abiertos"] = {}
    return []


def _cerrar(ab: dict) -> dict:
    return {"tipo": "evento_ataque", **ab,
            "duracion_s": round(ab["ts_ultima"] - ab["ts_inicio"], 3)}
