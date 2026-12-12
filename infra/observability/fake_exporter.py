#!/usr/bin/env python3
"""Exportador falso (tarea A13): sirve las mismas métricas que
`sensor/sensor.py` (http://127.0.0.1:9100/metrics) desde un archivo JSON, con
http.server de la biblioteca estándar. Permite validar el tablero de Grafana
sin sensor real (criterio A13: "con un exportador falso todos los paneles
muestran datos; ninguno vacío con el sensor real").

Los nombres de métrica son los del `contador` de sensor/sensor.py: alertas,
eventos, decisiones, errores, fp. Se sirven como líneas `nombre valor`, el
mismo formato de texto plano que el endpoint del sensor (la exposición
Prometheus acepta líneas sin HELP/TYPE).

Uso:
  fake_exporter.py [--datos metrics.json] [--puerto 9101]

El archivo JSON es un objeto con esos nombres, p. ej.:
  {"alertas": 12, "eventos": 3, "decisiones": 1, "errores": 0, "fp": 0}

Si el archivo falta o está malformado, se sirve todo a 0 (el exportador es
falso por diseño; nunca inventa cifras). El puerto por defecto es 9101 para
no chocar con el sensor real (:9100).
"""
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

METRICAS = ("alertas", "eventos", "decisiones", "errores", "fp")
AQUI = os.path.dirname(os.path.abspath(__file__))


def leer_metricas(ruta: str) -> dict:
    """Lee el JSON en cada petición; métricas ausentes o ilegibles valen 0."""
    datos = {}
    try:
        with open(ruta, encoding="utf-8") as f:
            cargado = json.load(f)
        if isinstance(cargado, dict):
            datos = cargado
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {k: datos.get(k, 0) for k in METRICAS}


def handler(ruta: str):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path != "/metrics":
                self.send_response(404)
                self.end_headers()
                return
            body = "\n".join(f"{k} {v}" for k, v in leer_metricas(ruta).items()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return H


def main() -> None:
    ap = argparse.ArgumentParser(description="exportador falso de métricas del sensor")
    ap.add_argument("--datos", default=os.path.join(AQUI, "metrics.json"),
                    help="archivo JSON con las métricas (por defecto metrics.json junto a este script)")
    ap.add_argument("--puerto", type=int, default=9101,
                    help="puerto local (9101 por defecto; el sensor real usa 9100)")
    args = ap.parse_args()
    if not os.path.exists(args.datos):
        print(f"aviso: {args.datos} no existe; se sirven métricas a 0", flush=True)
    print(f"exportador falso en http://127.0.0.1:{args.puerto}/metrics "
          f"(datos: {args.datos})", flush=True)
    HTTPServer(("127.0.0.1", args.puerto), handler(args.datos)).serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
