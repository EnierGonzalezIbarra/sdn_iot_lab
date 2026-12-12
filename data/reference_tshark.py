#!/usr/bin/env python3
"""Extractor de referencia v0 (tshark): misma definición de flujo que
data/features.py pero calculada con tshark, que no cuantiza. T09 compara ambos."""
import argparse
import csv
import subprocess

CAMPOS = ["ip.src", "ip.dst", "ip.proto", "tcp.srcport", "tcp.dstport",
          "udp.srcport", "udp.dstport", "frame.time_epoch", "frame.len",
          "tcp.flags.syn"]


def extraer(pcap: str) -> list[dict]:
    cmd = ["tshark", "-r", pcap, "-T", "fields", "-E", "separator=,"] + \
        [x for e in CAMPOS for x in ("-e", e)]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    flujos = {}
    for linea in out.splitlines():
        p = linea.split(",")
        if len(p) < len(CAMPOS):
            continue
        src, dst, proto = p[0], p[1], p[2]
        sport = int(p[3] or p[5] or 0)
        dport = int(p[4] or p[6] or 0)
        ts, ln = float(p[7]), int(p[8])
        syn = 1 if p[9] not in ("", "0") else 0
        clave = (src, dst, int(proto), sport, dport)
        f = flujos.setdefault(clave, {"ts": [], "bytes": 0, "paquetes": 0, "syn": 0})
        f["ts"].append(ts)
        f["bytes"] += ln
        f["paquetes"] += 1
        f["syn"] += syn
    salida = []
    for (src, dst, proto, sport, dport), f in flujos.items():
        iats = [b - a for a, b in zip(f["ts"], f["ts"][1:])]
        salida.append({
            "src_ip": src, "dst_ip": dst, "proto": proto, "sport": sport, "dport": dport,
            "duracion_s": round(max(f["ts"]) - min(f["ts"]), 6) if len(f["ts"]) > 1 else 0.0,
            "bytes": f["bytes"], "paquetes": f["paquetes"],
            "iat_medio_ms": round(sum(iats) / len(iats) * 1000, 6) if iats else 0.0,
            "syn_rate": round(f["syn"] / f["paquetes"], 4) if f["paquetes"] else 0.0,
        })
    return salida


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pcap", required=True)
    ap.add_argument("--salida", required=True)
    args = ap.parse_args()
    flujos = extraer(args.pcap)
    campos = ["src_ip", "dst_ip", "proto", "sport", "dport", "duracion_s",
              "bytes", "paquetes", "iat_medio_ms", "syn_rate"]
    with open(args.salida, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(flujos)
    print(f"{args.salida}: {len(flujos)} flujos (referencia tshark)")


if __name__ == "__main__":
    main()
