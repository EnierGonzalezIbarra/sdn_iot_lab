#!/usr/bin/env python3
"""Ejecuta las celdas de codigo de los cuadernos en orden, con semilla fija.

Solo stdlib: extrae las celdas del JSON (nbformat 4), las ejecuta con cwd en la
raiz del repositorio y escribe runs/notebooks/<nombre>.json (SALIDA) y, si el
cuaderno llena FILAS, runs/notebooks/<nombre>.csv. Un cuaderno que falla no
detiene a los demas; el estado queda en <nombre>.status.json.

Uso:
    python3 notebooks/run_notebooks.py notebooks/01_train.ipynb
    python3 notebooks/run_notebooks.py --all
"""
import argparse
import csv
import glob
import json
import os
import random
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "runs", "notebooks")
SEMILLA = 20261120


def celdas_codigo(ruta):
    with open(ruta, encoding="utf-8") as f:
        nb = json.load(f)
    if nb.get("nbformat") != 4:
        raise ValueError("se espera nbformat 4: " + ruta)
    salida = []
    for c in nb["cells"]:
        if c.get("cell_type") != "code":
            continue
        src = c["source"]
        salida.append("".join(src) if isinstance(src, list) else src)
    return salida


def volcar(nombre, ns):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, nombre + ".json"), "w", encoding="utf-8") as f:
        json.dump(ns["SALIDA"], f, ensure_ascii=False, indent=2, default=str)
    filas = ns.get("FILAS") or []
    if filas:
        # union de claves en primer orden de aparicion: un cuaderno puede
        # emitir filas heterogeneas (p. ej. E6 y E7 con metricas distintas)
        campos = list(filas[0].keys())
        for fila in filas[1:]:
            for k in fila:
                if k not in campos:
                    campos.append(k)
        with open(os.path.join(OUT, nombre + ".csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=campos, restval="")
            w.writeheader()
            w.writerows(filas)


def estado(nombre, datos):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, nombre + ".status.json"), "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("notebook", nargs="?", help="ruta a un .ipynb")
    ap.add_argument("--all", action="store_true", help="ejecuta todos los notebooks/*.ipynb")
    args = ap.parse_args()
    if bool(args.notebook) == bool(args.all):
        ap.error("da un notebook o --all")
    rutas = sorted(glob.glob(os.path.join(ROOT, "notebooks", "*.ipynb"))) if args.all \
        else [args.notebook]
    fallidos = []
    for ruta in rutas:
        ruta = ruta if os.path.isabs(ruta) else os.path.join(ROOT, ruta)
        nombre = os.path.splitext(os.path.basename(ruta))[0]
        ns = {"__name__": "__main__", "ROOT": ROOT, "OUT": OUT,
              "SEMILLA": SEMILLA, "SALIDA": {}, "FILAS": []}
        try:
            os.chdir(ROOT)
            random.seed(SEMILLA)
            for i, src in enumerate(celdas_codigo(ruta), 1):
                try:
                    exec(compile(src, "%s:celda%d" % (nombre, i), "exec"), ns)
                except Exception:
                    print("[FALLO] %s, celda %d" % (nombre, i), file=sys.stderr)
                    traceback.print_exc()
                    raise
            volcar(nombre, ns)
            estado(nombre, {"notebook": os.path.relpath(ruta, ROOT), "estado": "ok",
                            "semilla": SEMILLA})
            print("[OK]", nombre)
        except Exception as e:
            volcar(nombre, ns)
            mensaje = "%s: %s" % (type(e).__name__, e)
            estado(nombre, {"notebook": os.path.relpath(ruta, ROOT), "estado": "fallo",
                            "semilla": SEMILLA, "error": mensaje})
            fallidos.append(nombre)
            print("[FALLO]", nombre, mensaje, file=sys.stderr)
    print("resumen: %d ejecutados, %d fallidos" % (len(rutas), len(fallidos)))
    return 1 if fallidos else 0


if __name__ == "__main__":
    sys.exit(main())
