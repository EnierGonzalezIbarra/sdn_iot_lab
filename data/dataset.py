#!/usr/bin/env python3
"""Construye el dataset etiquetado v0 (equivalente a C6-lite) a partir de las
características extraídas. Las etiquetas de la v0 provienen de la generación
(ground truth del generador); el dataset real usa eval/label.py sobre corridas."""
import argparse
import csv

def etiqueta(f: dict) -> str:
    if f["src_ip"] == "10.20.0.66" and int(f["dport"]) == 1883:
        return "mqtt_flood"
    if f["src_ip"] == "10.20.0.66" and int(f["dport"]) == 8080:
        return "slowloris"
    if f["src_ip"] == "10.20.0.66" and float(f["syn_rate"]) >= 0.9:
        return "escaneo"
    return "normal"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--flujos", required=True, help="CSV de data/features.py")
    ap.add_argument("--salida", required=True)
    args = ap.parse_args()
    with open(args.flujos) as f:
        flujos = list(csv.DictReader(f))
    import hashlib
    for fl in flujos:
        # captura por hash determinista de la 5-tupla: reparte todas las clases
        # en las 10 capturas (una división secuencial dejaría clases sin test)
        clave = f"{fl['src_ip']}{fl['dst_ip']}{fl['proto']}{fl['sport']}{fl['dport']}"
        n = int(hashlib.md5(clave.encode()).hexdigest()[:4], 16)
        fl["captura"] = f"c{(n % 10) + 1:02d}"
        fl["etiqueta"] = etiqueta(fl)
    campos = list(flujos[0].keys())
    with open(args.salida, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(flujos)
    from collections import Counter
    print(f"{args.salida}: {len(flujos)} flujos, etiquetas={dict(Counter(x['etiqueta'] for x in flujos))}")


if __name__ == "__main__":
    main()
