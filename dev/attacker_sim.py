#!/usr/bin/env python3
"""Escaneo del catálogo para `dev/docker-compose.yml`.

Usa connect() sobre cada puerto: cada intento emite un SYN real, así que la
regla sid:1000001 de `sensor/rules/local.rules` dispara igual que con el
escaneo scapy de `attacks/attacks.py`. Sin dependencias externas.
"""
import argparse
import json
import socket
import time


def escanear(objetivo: str, n_puertos: int, duracion: float, timeout: float) -> dict:
    abiertos = []
    t0 = time.monotonic()
    for puerto in range(1, n_puertos + 1):
        if time.monotonic() - t0 >= duracion:
            break
        try:
            s = socket.create_connection((objetivo, puerto), timeout=timeout)
            abiertos.append(puerto)
            s.close()
        except OSError:
            pass
    return {"objetivo": objetivo, "puertos_barridos": min(n_puertos, puerto - 1),
            "abiertos": abiertos, "duracion_s": round(time.monotonic() - t0, 3)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--objetivo", default="10.20.0.200")
    ap.add_argument("--puertos", type=int, default=500)
    ap.add_argument("--duracion", type=float, default=20.0)
    ap.add_argument("--timeout", type=float, default=0.2)
    args = ap.parse_args()
    print(json.dumps(escanear(args.objetivo, args.puertos, args.duracion, args.timeout)),
          flush=True)


if __name__ == "__main__":
    main()
