#!/usr/bin/env python3
"""Extractor de flujos v0 (equivalente a B2/NFStream en el laboratorio real).

Campos por flujo: duracion_s, bytes, paquetes, iat_medio_ms.
La 'aproximación declarada' del extractor v0 cuantiza el IAT a la resolución
--iat-quant-ms (NFStream cuantiza de forma similar); la referencia (tshark) no.
T09 mide la diferencia de distribución por campo con K-S."""
import argparse
import csv

from scapy.all import rdpcap, IP, TCP, UDP


def extraer(pcap: str, iat_quant_ms: float = 0.0) -> list[dict]:
    flujos = {}
    orden = []
    for pkt in rdpcap(pcap):
        if IP not in pkt or (TCP not in pkt and UDP not in pkt):
            continue
        ip, l4 = pkt[IP], pkt[TCP] if TCP in pkt else pkt[UDP]
        proto = 6 if TCP in pkt else 17
        clave = (ip.src, ip.dst, proto, int(l4.sport), int(l4.dport))
        ts = float(pkt.time)
        if clave not in flujos:
            flujos[clave] = {"ts": [], "bytes": 0, "paquetes": 0, "syn": 0}
            orden.append(clave)
        f = flujos[clave]
        f["ts"].append(ts)
        f["bytes"] += len(pkt)
        f["paquetes"] += 1
        if TCP in pkt and int(l4.flags) & 0x02:
            f["syn"] += 1
    salida = []
    for clave in orden:
        f = flujos[clave]
        iats = [b - a for a, b in zip(f["ts"], f["ts"][1:])]
        if iats:
            medio = sum(iats) / len(iats) * 1000
            if iat_quant_ms > 0:
                medio = round(medio / iat_quant_ms) * iat_quant_ms
        else:
            medio = 0.0
        src, dst, proto, sport, dport = clave
        salida.append({
            "src_ip": src, "dst_ip": dst, "proto": proto,
            "sport": sport, "dport": dport,
            "duracion_s": round(max(f["ts"]) - min(f["ts"]), 6) if len(f["ts"]) > 1 else 0.0,
            "bytes": f["bytes"], "paquetes": f["paquetes"],
            "iat_medio_ms": round(medio, 6),
            "syn_rate": round(f["syn"] / f["paquetes"], 4) if f["paquetes"] else 0.0,
        })
    return salida


def a_csv(flujos: list[dict], ruta: str):
    campos = ["src_ip", "dst_ip", "proto", "sport", "dport", "duracion_s",
              "bytes", "paquetes", "iat_medio_ms", "syn_rate"]
    with open(ruta, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(flujos)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pcap", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--iat-quant-ms", type=float, default=0.0)
    args = ap.parse_args()
    flujos = extraer(args.pcap, args.iat_quant_ms)
    a_csv(flujos, args.salida)
    print(f"{args.salida}: {len(flujos)} flujos")


if __name__ == "__main__":
    main()
