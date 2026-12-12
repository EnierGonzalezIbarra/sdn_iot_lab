#!/usr/bin/env python3
"""Sensor IDS v0 (tarea B7-lite): Suricata (espejo) + correlación + política
M0-M3 + detector de contadores. Escribe decisiones en runs/lab/decisions.jsonl
y métricas en http://127.0.0.1:9100/metrics.

Uso: sensor.py --modo M3 --duracion 60 [--ofstats] [--solo-ofstats]
"""
import argparse
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from correlate import correlar
from eve_feed import EveFeed
from policy import decidir_y_aplicar, guardar_decision
from ofstats import OfstatsDetector

RUNS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs")
EVE = os.path.join(RUNS, "lab", "suricata", "eve.json")
DECISIONES = os.path.join(RUNS, "lab", "decisions.jsonl")

contador = {"alertas": 0, "eventos": 0, "decisiones": 0, "errores": 0, "fp": 0}


def metrics_server():
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path == "/metrics":
                body = "\n".join(
                    f"{k} {v}" for k, v in contador.items()).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404), self.end_headers()

    HTTPServer(("127.0.0.1", 9100), H).serve_forever()


def es_benigno(src_ip: str) -> bool:
    """FP potencial: decisiones sobre dispositivos sin ataque activo.
    La lista de atacantes activos la lleva el bucle principal (ground truth)."""
    return src_ip not in estado["atacantes"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", default="M3", choices=["M0", "M1", "M2", "M3"])
    ap.add_argument("--duracion", type=float, default=60)
    ap.add_argument("--ofstats", action="store_true")
    ap.add_argument("--solo-ofstats", action="store_true")
    ap.add_argument("--puertos", default="", help="json {'10.20.0.66': ofport,...}")
    args = ap.parse_args()

    threading.Thread(target=metrics_server, daemon=True).start()
    feed = EveFeed(EVE)
    estado = {"abiertos": {}, "atacantes": set()}
    t0 = time.monotonic()

    ofdet = None
    if args.ofstats or args.solo_ofstats:
        puertos = json.loads(args.puertos) if args.puertos else {}
        ofdet = OfstatsDetector(puertos)

    while time.monotonic() - t0 < args.duracion:
        estado["reloj"] = max(float(estado.get("reloj", 0.0)), time.time())
        alertas = []
        if not args.solo_ofstats:
            for linea in feed.nuevas():
                try:
                    a = json.loads(linea)
                except Exception:
                    contador["errores"] += 1
                    continue
                if a.get("event_type") == "alert":
                    contador["alertas"] += 1
                    a.setdefault("timestamp_epoch", time.time())
                    alertas.append(a)
        eventos = correlar(alertas, estado)
        contador["eventos"] += len(eventos)
        for ev in eventos:
            # el origen del ataque es su src_ip
            src = ev.get("src_ip", "")
            estado["atacantes"].add(src)
            dec = decidir_y_aplicar(ev, args.modo, src,
                                    timeout_s=int(os.environ.get("MIT_TIMEOUT_S", "60")))
            dec.update({"origen": "suricata", "ataque": ev.get("ataque"), "src_ip": src})
            guardar_decision(dec, DECISIONES)
            contador["decisiones"] += 1
            estado["atacantes"].discard(src)  # solo el evento actual cuenta como ataque
        if ofdet:
            for s in ofdet.paso():
                dec = decidir_y_aplicar(s, args.modo, s["objetivo_ip"],
                                        timeout_s=int(os.environ.get("MIT_TIMEOUT_S", "60")))
                dec.update({"origen": "ofstats", "pps": s.get("pps")})
                guardar_decision(dec, DECISIONES)
                contador["decisiones"] += 1
        time.sleep(0.2)

    print(json.dumps(contador), flush=True)


if __name__ == "__main__":
    main()
