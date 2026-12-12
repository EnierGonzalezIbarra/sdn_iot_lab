#!/usr/bin/env python3
"""Simulador de dispositivo IoT para `dev/docker-compose.yml`.

MQTT 3.1.1 (CONNECT + PUBLISH QoS 0) escrito con la biblioteca estándar para
que el contenedor no necesite pip, y una descarga HTTP periódica. Es el
equivalente mínimo de `devices/device.py` dentro del mini-laboratorio.
"""
import argparse
import json
import socket
import time
import urllib.request


def _longitud_restante(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n % 128
        n //= 128
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            return bytes(out)


def _paquete(tipo: int, cuerpo: bytes) -> bytes:
    return bytes([tipo]) + _longitud_restante(len(cuerpo)) + cuerpo


def conectar(broker: str, puerto: int, client_id: str) -> socket.socket:
    cid = client_id.encode()
    cuerpo = (b"\x00\x04MQTT\x04\x02\x00\x1e" + len(cid).to_bytes(2, "big") + cid)
    s = socket.create_connection((broker, puerto), timeout=5)
    s.sendall(_paquete(0x10, cuerpo))  # CONNECT, clean session
    if s.recv(4)[:1] != b"\x20":  # CONNACK
        s.close()
        raise RuntimeError("CONNACK no recibido")
    return s


def publicar(s: socket.socket, tema: str, payload: str) -> None:
    t = tema.encode()
    s.sendall(_paquete(0x30, len(t).to_bytes(2, "big") + t + payload.encode()))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--broker", default="10.20.0.200")
    ap.add_argument("--http", default="10.20.0.201")
    ap.add_argument("--id", default="dev00")
    ap.add_argument("--periodo", type=float, default=1.0)
    ap.add_argument("--duracion", type=float, default=0.0, help="0 = indefinido")
    args = ap.parse_args()

    s = conectar(args.broker, 1883, args.id)
    tema = f"{args.id}/telemetria"
    enviados = errores = 0
    t0 = time.monotonic()
    try:
        while not args.duracion or time.monotonic() - t0 < args.duracion:
            try:
                publicar(s, tema, json.dumps({"id": args.id, "seq": enviados,
                                              "ts": time.time()}))
                enviados += 1
            except OSError:
                errores += 1
            if enviados % 10 == 0:
                try:
                    urllib.request.urlopen(f"http://{args.http}:8080/download.bin",
                                           timeout=5).read()
                except Exception:
                    errores += 1
            time.sleep(args.periodo)
    finally:
        s.close()
        print(json.dumps({"id": args.id, "enviados": enviados, "errores": errores}),
              flush=True)


if __name__ == "__main__":
    main()
