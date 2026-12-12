#!/usr/bin/env python
"""Genera contracts/devices.yml (inventario determinista de 100 dispositivos).

Las MAC siguen el patrón 02:00:00:00:00:<último octeto IP> y los dispositivos
ocupan 10.20.0.11-110. srv=.200, atacante=.66, honeypot=.201.
Se ejecuta una vez; el resultado queda congelado en el repositorio.
"""
import json
import pathlib

TIPOS = ["termostato", "camara", "enchufe", "sensor_mov", "puerta"]
PERIODOS = [1000, 2000, 5000, 10000]

lines = [
    "version: 1",
    "# Inventario del laboratorio v0 (demo). Congelado: cambiar por contracts/CHANGES/.",
    "red: {rango: 10.20.0.0/24, gateway: null, nota: 'sin ruta por defecto: aislado'}",
    "infra:",
    "  srv: {id: srv, mac: '02:00:00:00:00:c8', ip: 10.20.0.200, mqtt: 1883, mqtt_tls: 8883, http: 8080}",
    "  honeypot: {id: hp, mac: '02:00:00:00:00:c9', ip: 10.20.0.201}",
    "  atacante: {id: atk, mac: '02:00:00:00:00:42', ip: 10.20.0.66}",
    "dispositivos:",
]
for i in range(100):
    ip_last = 11 + i
    ip = f"10.20.0.{ip_last}"
    mac = f"02:00:00:00:00:{ip_last:02x}"
    tipo = TIPOS[i % len(TIPOS)]
    periodo = PERIODOS[i % len(PERIODOS)]
    lines.append(
        f"  - {{id: dev{i:02d}, mac: '{mac}', ip: '{ip}', tipo: {tipo}, "
        f"periodo_ms: {periodo}, tema: dev{i:02d}/telemetria}}"
    )

dest = pathlib.Path(__file__).resolve().parent.parent / "contracts" / "devices.yml"
dest.write_text("\n".join(lines) + "\n", encoding="utf-8")

# El controlador (stdlib puro, sin yaml) lee la misma información en JSON
inv = {
    "version": 1,
    "red": "10.20.0.0/24",
    "infra": {
        "srv": {"mac": "02:00:00:00:00:c8", "ip": "10.20.0.200"},
        "honeypot": {"mac": "02:00:00:00:00:c9", "ip": "10.20.0.201"},
        "atacante": {"mac": "02:00:00:00:00:42", "ip": "10.20.0.66"},
    },
    "dispositivos": [
        {"id": f"dev{i:02d}", "mac": f"02:00:00:00:00:{11 + i:02x}",
         "ip": f"10.20.0.{11 + i}", "tipo": TIPOS[i % len(TIPOS)],
         "periodo_ms": PERIODOS[i % len(PERIODOS)]}
        for i in range(100)
    ],
}
dest_json = pathlib.Path(__file__).resolve().parent.parent / "contracts" / "devices.json"
dest_json.write_text(json.dumps(inv, indent=1) + "\n", encoding="utf-8")
print(f"escritos {dest} y {dest_json} (100 dispositivos)")
