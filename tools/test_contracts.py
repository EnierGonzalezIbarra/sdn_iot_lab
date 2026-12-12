#!/usr/bin/env python3
"""Validación de contratos v0 (W0.2-lite): estructura de devices.yml/json y
coherencia MAC↔IP. Falla en rojo si algo no cuadra."""
import json
import sys

import yaml

sys.path.insert(0, "/home/enier/Projects/sdn")


def main():
    errores = []
    inv = yaml.safe_load(open("/home/enier/Projects/sdn/contracts/devices.yml"))
    inv_json = json.load(open("/home/enier/Projects/sdn/contracts/devices.json"))

    if inv["version"] != 1:
        errores.append("devices.yml: version != 1")
    if len(inv["dispositivos"]) != len(inv_json["dispositivos"]):
        errores.append("devices.yml y devices.json difieren en número de dispositivos")
    for d in inv["dispositivos"]:
        ultimo = int(d["ip"].rsplit(".", 1)[1])
        esperada = f"02:00:00:00:00:{ultimo:02x}"
        if d["mac"] != esperada:
            errores.append(f"{d['id']}: mac {d['mac']} != patrón {esperada}")
        if not d["ip"].startswith("10.20.0."):
            errores.append(f"{d['id']}: ip {d['ip']} fuera del rango")
    ips = [d["ip"] for d in inv["dispositivos"]]
    if len(ips) != len(set(ips)):
        errores.append("IPs duplicadas en el inventario")

    if errores:
        for e in errores:
            print(f"FALLO: {e}")
        sys.exit(1)
    print(f"contratos OK: {len(inv['dispositivos'])} dispositivos, MAC↔IP coherentes")


if __name__ == "__main__":
    main()
