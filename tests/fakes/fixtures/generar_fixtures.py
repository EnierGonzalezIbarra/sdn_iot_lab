#!/usr/bin/env python3
"""Generador de fixtures sintéticas v0 (tarea W0.3): muestras de EVE de
Suricata, flujos, ofstats, decisiones y ground truth coherentes con
contracts/*.schema.json. Determinista (semilla fija 20261120, misma marca
temporal base que contracts/examples/).

Esto NO es evidencia: se usa para desarrollar pruebas sin laboratorio.
Uso: `.venv/bin/python tests/fakes/fixtures/generar_fixtures.py [dir]`
(sin argumentos escribe junto al generador, en tests/fakes/fixtures/).
"""
import json
import os
import random
import sys

BASE_TS = 1797084131.0
SEED = 20261120
SIDS = {1000001: "escaneo", 1000002: "mqtt_flood",
        1000003: "slowloris", 1000004: "arp_anomalo"}
ATACANTE = "10.20.0.66"
SRV = "10.20.0.200"


def generar(dir_dest: str) -> dict:
    """Escribe las cinco fixtures en dir_dest y devuelve {nombre: ruta}."""
    rng = random.Random(SEED)
    os.makedirs(dir_dest, exist_ok=True)

    # --- eve.json: alertas del atacante al servidor (esquema alert) ---
    eve = []
    for i in range(12):
        sid = list(SIDS)[i % len(SIDS)]
        eve.append({
            "timestamp": f"2026-12-12T14:{2 + i // 6:02d}:{i:02d}Z",
            "timestamp_epoch": BASE_TS + i * 0.7,
            "event_type": "alert",
            "flow_id": 1000000 + i,
            "src_ip": ATACANTE,
            "dest_ip": SRV,
            "proto": "ARP" if sid == 1000004 else "TCP",
            "alert": {
                "signature_id": sid,
                "signature": f"{SIDS[sid]} sintetico sid {sid}",
                "severity": 2 + (i % 2),
                "category": "Attempted Information Leak" if sid == 1000001 else "Misc Attack",
            },
        })

    # --- flows.json: flujos del laboratorio (esquema flow) ---
    flows = [
        {"src_ip": "10.20.0.11", "dst_ip": SRV, "proto": 6, "sport": 40000, "dport": 1883,
         "duracion_s": 1.83, "bytes": 3775, "paquetes": 20, "iat_medio_ms": 96.0,
         "syn_rate": 0.0, "captura": "c09", "etiqueta": "normal"},
        {"src_ip": ATACANTE, "dst_ip": SRV, "proto": 6, "sport": 51234, "dport": 22,
         "duracion_s": 0.05, "bytes": 44, "paquetes": 1, "iat_medio_ms": 0.0,
         "syn_rate": 1.0, "captura": "c10", "etiqueta": "escaneo"},
        {"src_ip": "10.20.0.12", "dst_ip": SRV, "proto": 6, "sport": 41000, "dport": 8080,
         "duracion_s": 12.4, "bytes": 8210, "paquetes": 31, "iat_medio_ms": 401.3,
         "syn_rate": 0.0, "captura": "c10", "etiqueta": "normal"},
    ]
    for f in flows:  # jitter determinista dentro de los rangos del esquema
        f["bytes"] += rng.randint(0, 64)
        f["iat_medio_ms"] = round(f["iat_medio_ms"] + rng.random(), 3)

    # --- ofstats.json: contadores OpenFlow (esquema ofstats) ---
    ofstats = {
        "1": {"rx_packets": 1200, "tx_packets": 900, "rx_bytes": 96000,
              "tx_bytes": 72000, "rx_dropped": 0, "tx_dropped": 0},
        "2": {"rx_packets": 3500, "tx_packets": 3000, "rx_bytes": 280000,
              "tx_bytes": 240000, "rx_dropped": 1, "tx_dropped": 0},
    }

    # --- decisiones.jsonl: política de respuesta (esquema decision) ---
    decisiones = [
        {"accion": "cuarentena", "ok": True, "aplicada": True, "objetivo_ip": ATACANTE,
         "timeout_s": 60, "ts": BASE_TS + 1.5, "origen": "suricata", "ataque": "mqtt_flood",
         "sid": 1000002, "alertas": 3},
        {"accion": "observar", "ok": True, "aplicada": False, "ts": BASE_TS + 2.5,
         "origen": "suricata", "ataque": "arp_anomalo", "sid": 1000004, "alertas": 1},
    ]

    # --- ground_truth.jsonl: ejecuciones de ataque (esquema ground_truth) ---
    gt = [
        {"ts_inicio": BASE_TS, "ts_fin": BASE_TS + 6.0, "ataque": "mqtt_flood",
         "variante": "default", "objetivo_ip": SRV, "conexiones": 40, "publicaciones": 2000},
        {"ts_inicio": BASE_TS + 7.0, "ts_fin": BASE_TS + 13.0, "ataque": "escaneo",
         "variante": "reducida", "objetivo_ip": SRV, "paquetes": 500, "tasa_pps": 45},
    ]

    rutas = {}
    for nombre, contenido in (("eve.json", eve), ("flows.json", flows),
                              ("ofstats.json", ofstats)):
        ruta = os.path.join(dir_dest, nombre)
        with open(ruta, "w") as f:
            json.dump(contenido, f, indent=1, ensure_ascii=False)
        rutas[nombre] = ruta
    for nombre, filas in (("decisiones.jsonl", decisiones), ("ground_truth.jsonl", gt)):
        ruta = os.path.join(dir_dest, nombre)
        with open(ruta, "w") as f:
            for fila in filas:
                f.write(json.dumps(fila, ensure_ascii=False) + "\n")
        rutas[nombre] = ruta
    return rutas


if __name__ == "__main__":
    destino = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    print(json.dumps(generar(destino), indent=1))
