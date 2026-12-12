#!/usr/bin/env python3
"""Perfil de dispositivo IoT v0: telemetría MQTT periódica, descarga HTTP y ping
ocasional. Cada publicación se registra en runs/lab/devices/<id>.jsonl para que
T12 pueda medir el periodo real frente a la ficha del inventario."""
import argparse
import json
import os
import random
import ssl
import subprocess
import sys
import time

import paho.mqtt.client as mqtt
import urllib.request

RUNS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--ip", default="10.20.0.200", help="IP del broker/servidor")
    ap.add_argument("--periodo", type=float, default=1.0)
    ap.add_argument("--tema", default=None)
    ap.add_argument("--duracion", type=float, default=0, help="0 = hasta SIGTERM")
    ap.add_argument("--tls", action="store_true")
    args = ap.parse_args()
    tema = args.tema or f"{args.id}/telemetria"

    os.makedirs(os.path.join(RUNS, "lab", "devices"), exist_ok=True)
    registro = open(os.path.join(RUNS, "lab", "devices", f"{args.id}.jsonl"), "a", buffering=1)

    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=args.id,
                          protocol=mqtt.MQTTv311)
    if args.tls:
        contexto = ssl.create_default_context()
        contexto.check_hostname = False
        contexto.verify_mode = ssl.CERT_NONE  # certificado autofirmado del laboratorio
        cliente.tls_set_context(contexto)
    try:
        cliente.connect(args.ip, 8883 if args.tls else 1883, keepalive=30)
        cliente.loop_start()
    except Exception as e:
        print(json.dumps({"error_mqtt": str(e)}), flush=True)
        sys.exit(1)

    enviados, errores = 0, 0
    t0 = time.monotonic()
    while True:
        try:
            payload = {"id": args.id, "ts": time.time(), "seq": enviados,
                       "valor": round(random.random() * 100, 2)}
            info = cliente.publish(tema, json.dumps(payload), qos=0)
            info.wait_for_publish(timeout=5)
            registro.write(json.dumps({"ts": time.time(), "seq": enviados}) + "\n")
            enviados += 1
        except Exception:
            errores += 1
        if enviados % 10 == 0:
            try:
                urllib.request.urlopen(f"http://{args.ip}:8080/download.bin", timeout=5).read()
            except Exception:
                errores += 1
        if enviados % 20 == 0:
            r = subprocess.run(["ping", "-c1", "-W1", args.ip], capture_output=True)
            if r.returncode != 0:
                errores += 1
        if args.duracion and time.monotonic() - t0 >= args.duracion:
            break
        time.sleep(args.periodo)

    registro.write(json.dumps({"fin": True, "enviados": enviados, "errores": errores}) + "\n")
    print(json.dumps({"id": args.id, "enviados": enviados, "errores": errores}), flush=True)


if __name__ == "__main__":
    main()
