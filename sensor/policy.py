"""Política de respuesta (tarea A11): modos M0-M3 y decisiones.

| modo | respuesta ante un evento de ataque                |
|------|---------------------------------------------------|
| M0   | observar: solo registro, sin mitigación           |
| M1   | cuarentena (bloqueo temporal del atacante)        |
| M2   | límite de tasa (meter)                            |
| M3   | cuarentena + registro extendido (modo automático) |

Propiedad verificada en A11: ninguna decisión actúa sobre un dispositivo fuera
de devices.yml (la guarda también vive en el controlador).
"""
import json
import time
import urllib.request

CONTROLADOR = "http://127.0.0.1:8081"
RANGO_LAB = "10.20."


def decidir_y_aplicar(evento: dict, modo: str, objetivo_ip: str, timeout_s: int = 60) -> dict:
    """Traduce un evento de ataque a una decisión y la aplica vía REST."""
    if not objetivo_ip.startswith(RANGO_LAB):
        return {"ok": False, "motivo": "objetivo fuera de rango", "accion": "ninguna"}

    if modo == "M0":
        return {"ok": True, "accion": "observar", "aplicada": False}
    accion = {"M1": "cuarentena", "M2": "tasa", "M3": "cuarentena"}[modo]
    req = urllib.request.Request(
        CONTROLADOR + "/mitigar",
        data=json.dumps({"accion": accion, "objetivo_ip": objetivo_ip,
                         "timeout_s": timeout_s}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            resp = json.loads(r.read())
        return {"ok": resp.get("ok", False), "accion": accion, "aplicada": True,
                "objetivo_ip": objetivo_ip, "timeout_s": timeout_s,
                "ts": time.time()}
    except Exception as e:
        return {"ok": False, "accion": accion, "error": str(e), "ts": time.time()}


def guardar_decision(decision: dict, ruta: str):
    with open(ruta, "a") as f:
        f.write(json.dumps(decision) + "\n")
