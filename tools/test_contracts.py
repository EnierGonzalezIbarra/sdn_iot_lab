#!/usr/bin/env python3
"""Validación de contratos v0 (W0.2): inventario MAC↔IP y ejemplos de los
esquemas flow, alert, ground_truth, decision y ofstats. Falla en rojo si algo
no cuadra; sin jsonschema avisa y omite solo los ejemplos."""
import json
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, ROOT)

EJEMPLOS = ("flow", "alert", "ground_truth", "decision", "ofstats")


def main():
    errores = []
    inv = yaml.safe_load(open(os.path.join(ROOT, "contracts/devices.yml")))
    inv_json = json.load(open(os.path.join(ROOT, "contracts/devices.json")))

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

    validar_ejemplos(errores)

    if errores:
        for e in errores:
            print(f"FALLO: {e}")
        sys.exit(1)
    print(f"contratos OK: {len(inv['dispositivos'])} dispositivos, MAC↔IP coherentes")


def validar_ejemplos(errores: list):
    try:
        from jsonschema import Draft7Validator
    except ImportError:
        print("AVISO: jsonschema no instalado; se omiten los ejemplos de contracts/examples/ "
              "(instalar con .venv/bin/pip install jsonschema)")
        return
    for nombre in EJEMPLOS:
        esquema = os.path.join(ROOT, "contracts", f"{nombre}.schema.json")
        ejemplo = os.path.join(ROOT, "contracts", "examples", f"{nombre}.json")
        try:
            Draft7Validator(json.load(open(esquema))).validate(json.load(open(ejemplo)))
        except Exception as e:
            errores.append(f"contracts/examples/{nombre}.json: {e}")
    print(f"ejemplos OK: {len(EJEMPLOS)} esquemas draft-07 validados")


if __name__ == "__main__":
    main()
