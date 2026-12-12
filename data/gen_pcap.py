#!/usr/bin/env python3
"""Genera el PCAP sintético de referencia v0 (T05/T09/T12): tráfico benigno
IoT + ataques del catálogo. El PCAP resultante se congela con su SHA-256.

Para las cifras del artículo este generador se sustituye por las capturas reales
del laboratorio (C5/C6); aquí sirve para demostrar el pipeline de medición."""
import argparse
import hashlib
import os
import random

from scapy.all import PcapWriter, Ether, IP, TCP, UDP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BENIGNOS = 60       # flujos benignos (IoT → broker)
FLUJO_PKS = 20
ATTACK_PORTS = 60   # paquetes del escaneo
FLOOD_PKS = 150


def flujo(w, src, dst, sport, dport, n, periodo_ms, marca_fin=None):
    t = 0.0
    for i in range(n):
        payload = bytes([random.randint(32, 126)] * random.randint(60, 200))
        pkt = Ether(src="02:00:00:00:00:66", dst="02:00:00:00:00:c8") / \
            IP(src=src, dst=dst) / TCP(sport=sport, dport=dport, flags="PA") / payload
        pkt.time = t
        w.write(pkt)
        t += periodo_ms / 1000.0 * random.uniform(0.8, 1.2)
    if marca_fin:
        pkt = Ether(src="02:00:00:00:00:66", dst="02:00:00:00:00:c8") / \
            IP(src=src, dst=dst) / TCP(sport=sport, dport=dport, flags="S")
        pkt.time = t
        w.write(pkt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default=os.path.join(ROOT, "data/lab_v0.pcap"))
    ap.add_argument("--semilla", type=int, default=20261120)
    args = ap.parse_args()
    random.seed(args.semilla)

    os.makedirs(os.path.dirname(args.salida), exist_ok=True)
    w = PcapWriter(args.salida, linktype=1, sync=True)
    t = 0.0

    # benigno: dispositivos → broker (MQTT tcp 1883 con periodicidad variada)
    for i in range(BENIGNOS):
        flujo(w, f"10.20.0.{11 + i}", "10.20.0.200", 40000 + i, 1883, FLUJO_PKS,
              random.choice([50, 100, 250]))

    # escaneo: SYN a puertos 1-500 de una IP del rango
    for p in range(1, ATTACK_PORTS + 1):
        pkt = Ether(src="02:00:00:00:00:42", dst="02:00:00:00:00:1b") / \
            IP(src="10.20.0.66", dst="10.20.0.27") / TCP(sport=45000 + p, dport=p, flags="S")
        pkt.time = t
        w.write(pkt)
        t += 0.006

    # inundación MQTT: 6 flujos de 25 publicaciones para repartir clases por captura
    for i in range(6):
        for _ in range(25):
            pkt = Ether(src="02:00:00:00:00:42", dst="02:00:00:00:00:c8") / \
                IP(src="10.20.0.66", dst="10.20.0.200") / \
                TCP(sport=46000 + i, dport=1883, flags="PA") / (b"x" * 64)
            pkt.time = t
            w.write(pkt)
            t += 0.005

    # slowloris: sockets largos con poco tráfico
    for i in range(45):
        pkt = Ether(src="02:00:00:00:00:42", dst="02:00:00:00:00:c8") / \
            IP(src="10.20.0.66", dst="10.20.0.200") / TCP(sport=47000 + i, dport=8080, flags="S")
        pkt.time = t
        w.write(pkt)
        t += 0.01

    w.close()
    sha = hashlib.sha256(open(args.salida, "rb").read()).hexdigest()
    with open(args.salida + ".sha256", "w") as f:
        f.write(f"{sha}  {os.path.basename(args.salida)}\n")
    print(f"{args.salida} ({os.path.getsize(args.salida)} B) sha256={sha[:16]}…")


if __name__ == "__main__":
    main()
