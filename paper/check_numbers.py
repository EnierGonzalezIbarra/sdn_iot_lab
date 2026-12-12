#!/usr/bin/env python3
"""Traza las cifras del articulo a su origen (cuaderno o CSV).

Escanea `paper/*.md` y el texto de `paper/*.docx`. Compara los tokens numericos
que quedan en prosa contra `paper/numbers.json` (token -> ruta de origen). Sale
0 si todas las cifras estan trazadas; 1 y lista las no trazadas si no.

Para construir el manifest desde la evidencia disponible:

    python3 paper/check_numbers.py --from-evidence

Solo stdlib. `--from-evidence` sobreescribe `numbers.json`; el manifest
entregado esta vacio porque no hay corrida publicable.
"""
import argparse
import csv
import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAPER = os.path.join(ROOT, "paper")
MANIFEST = os.path.join(PAPER, "numbers.json")

# Solo cuentan cifras de resultado en prosa. Se descartan codigo, identificadores
# de tarea/compuerta/version (T10, G0-G5, v0), anios y fechas, y direcciones IP.
NUMERO = re.compile(r"(?<![\w])\d+(?:[.,]\d+)*(?![\w])")
IDENTIFICADOR = re.compile(r"[A-Za-z]+\d+(?:[-_][A-Za-z]*\d*)*")
ANIO = re.compile(r"\b(?:19|20)\d{2}\b")


def texto_docx(ruta):
    with zipfile.ZipFile(ruta) as z:
        xml = z.read("word/document.xml")
    raiz = ET.fromstring(xml)
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    return "\n".join(n.text or "" for n in raiz.iter(ns + "t"))


def tokens(texto):
    t = re.sub(r"```.*?```", " ", texto, flags=re.S)
    t = re.sub(r"`[^`]*`", " ", t)
    t = IDENTIFICADOR.sub(" ", t)
    t = ANIO.sub(" ", t)
    # IP y rutas con muchos puntos no son cifras de resultado
    t = re.sub(r"\b(?:\d+\.){2,}\d+(?:/\d+)?\b", " ", t)
    return NUMERO.findall(t)


def localizar():
    hallazgos = {}
    for ruta in sorted(glob.glob(os.path.join(PAPER, "*.md")) +
                       glob.glob(os.path.join(PAPER, "*.docx"))):
        try:
            texto = texto_docx(ruta) if ruta.endswith(".docx") else \
                open(ruta, encoding="utf-8").read()
        except (OSError, zipfile.BadZipFile, ET.ParseError) as e:
            print("no se pudo leer", ruta, e, file=sys.stderr)
            continue
        for tok in tokens(texto):
            hallazgos.setdefault(tok, set()).add(os.path.relpath(ruta, ROOT))
    return hallazgos


def desde_evidencia(salida):
    manifest = {}
    for ruta in sorted(glob.glob(os.path.join(ROOT, "evidence-demo", "T*", "summary.csv"))):
        origen = os.path.relpath(ruta, ROOT)
        with open(ruta, newline="") as f:
            for fila in csv.DictReader(f):
                for col in ("n", "mediana", "q1", "q3", "iqr", "media", "desv",
                            "ic95_lo", "ic95_hi"):
                    v = fila.get(col, "")
                    if v:
                        manifest.setdefault(v, origen)
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("manifest construido:", salida, "| numeros trazables:", len(manifest))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-evidence", action="store_true",
                    help="construye el manifest desde evidence-demo/*/summary.csv")
    ap.add_argument("--output", default=MANIFEST,
                    help="ruta del manifest (por defecto paper/numbers.json)")
    args = ap.parse_args()
    if args.from_evidence:
        return desde_evidencia(args.output)
    with open(MANIFEST, encoding="utf-8") as f:
        manifest = json.load(f)
    hallazgos = localizar()
    sin_trazar = {tok: sorted(fuentes) for tok, fuentes in hallazgos.items()
                  if tok not in manifest}
    if not sin_trazar:
        print("check_numbers OK: %d tokens numericos, todos trazados a %s" %
              (len(hallazgos), os.path.relpath(MANIFEST, ROOT)))
        return 0
    print("check_numbers FALLO: %d cifras sin trazar en numbers.json" % len(sin_trazar))
    for tok in sorted(sin_trazar, key=lambda x: (len(x), x)):
        print("  %s -> %s" % (tok, ", ".join(sin_trazar[tok])))
    return 1


if __name__ == "__main__":
    sys.exit(main())
