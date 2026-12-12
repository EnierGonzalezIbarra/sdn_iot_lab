"""A11: política M0-M3. Re-exporta ``sensor/policy.py`` y añade la guarda de
inventario que exige la propiedad A11: ninguna decisión sobre un IP que no esté
en ``contracts/devices.yml`` (el controlador lleva la misma guarda por MAC).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sensor.policy import CONTROLADOR, RANGO_LAB, decidir_y_aplicar as _decidir_v0  # noqa: E402
from sensor.policy import guardar_decision  # noqa: E402


def inventario_ips() -> set[str]:
    """IPs de dispositivos e infraestructura del inventario congelado."""
    with open(os.path.join(ROOT, "contracts/devices.json")) as f:
        inv = json.load(f)
    ips = {d["ip"] for d in inv["dispositivos"]}
    ips.update(item["ip"] for item in inv["infra"].values())
    return ips


def decidir_y_aplicar(evento: dict, modo: str, objetivo_ip: str, timeout_s: int = 60) -> dict:
    """Como la v0, pero sin decidir sobre dispositivos fuera del inventario."""
    if objetivo_ip not in inventario_ips():
        return {"ok": False, "motivo": "dispositivo fuera de devices.yml", "accion": "ninguna"}
    return _decidir_v0(evento, modo, objetivo_ip, timeout_s)


__all__ = ["CONTROLADOR", "RANGO_LAB", "inventario_ips", "decidir_y_aplicar", "guardar_decision"]
