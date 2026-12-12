#!/usr/bin/env python3
"""C5: orquestación de una corrida de evaluación. Solo se ejecuta en el host,
leyendo archivos ya producidos por una corrida del laboratorio: no Levanta ni
detiene contenedores, namespaces ni OVS. Para eso está `bench/`.

    python3 eval/run.py --flujos F.csv --ground-truth GT.jsonl \
        --decisiones D.jsonl --salida DIR [--config C.json]

Escribe `flujos_etiquetados.csv`, `metrics.json` y `manifest.json` (SHA-256 de
cada entrada y de la configuración). `--self-test` usa datos sintéticos en un
directorio temporal y no necesita laboratorio ni dependencias externas.
"""
import argparse
import csv
import hashlib
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from eval import label, metrics  # noqa: E402

TOLERANCIA_S = 0.1  # Empareja decisiones con flujos por marca de tiempo exacta.


def sha256(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def leer_flujos(ruta: str) -> list[dict]:
    with open(ruta, newline="") as f:
        return [dict(fila) for fila in csv.DictReader(f)]


def cargar_decisiones(ruta: str | None) -> list[dict]:
    if not ruta:
        return []
    with open(ruta) as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def predecir(flujos: list[dict], decisiones: list[dict], tolerancia_s: float) -> list[dict]:
    """Copias de los flujos con `prediccion`: 'ataque' si hay una decisión del
    mismo src_ip cerca en el tiempo (el correlador v0 dispara en 5 s)."""
    por_origen: dict[str, list[float]] = {}
    for d in decisiones:
        try:
            ts = float(d["ts"])
        except (KeyError, TypeError, ValueError):
            continue
        por_origen.setdefault(d.get("src_ip", ""), []).append(ts)
    salida = []
    for flujo in flujos:
        ts = float(flujo["ts"])
        cerca = any(abs(t - ts) <= tolerancia_s
                    for t in por_origen.get(flujo.get("src_ip", ""), []))
        salida.append({**flujo, "prediccion": "ataque" if cerca else "normal"})
    return salida


def confusion(flujos: list[dict]) -> tuple[int, int, int, int]:
    tp = fp = fn = tn = 0
    for f in flujos:
        real, pred = f["etiqueta"] == "ataque", f["prediccion"] == "ataque"
        if real and pred:
            tp += 1
        elif real:
            fn += 1
        elif pred:
            fp += 1
        else:
            tn += 1
    return tp, fp, fn, tn


def corrida(flujos_csv: str, gt_jsonl: str, salida: str,
            decisiones_jsonl: str | None = None, config: dict | None = None,
            tolerancia_s: float = TOLERANCIA_S) -> dict:
    """Etiqueta, mide y escribe el manifiesto. No toca el laboratorio."""
    os.makedirs(salida, exist_ok=True)
    flujos = predecir(label.etiquetar(leer_flujos(flujos_csv),
                                      label.cargar_ventanas(gt_jsonl)),
                      cargar_decisiones(decisiones_jsonl), tolerancia_s)
    resultado = metrics.evaluar(*confusion(flujos))

    ruta_flujos = os.path.join(salida, "flujos_etiquetados.csv")
    campos = list(flujos[0]) if flujos else ["id", "ts", "src_ip", "dst_ip",
                                            "etiqueta", "ataque", "prediccion"]
    with open(ruta_flujos, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(flujos)
    ruta_metrics = os.path.join(salida, "metrics.json")
    with open(ruta_metrics, "w") as f:
        json.dump(resultado, f, indent=2, sort_keys=True)

    entradas = {"flujos": {"ruta": flujos_csv, "sha256": sha256(flujos_csv)},
                "ground_truth": {"ruta": gt_jsonl, "sha256": sha256(gt_jsonl)}}
    if decisiones_jsonl:
        entradas["decisiones"] = {"ruta": decisiones_jsonl, "sha256": sha256(decisiones_jsonl)}
    config = dict(config or {})
    manifest = {
        "version": 1,
        "tipo": "corrida-eval-v0",
        "config": config,
        "config_sha256": hashlib.sha256(
            json.dumps(config, sort_keys=True).encode()).hexdigest(),
        "entradas": entradas,
        "resultado": resultado,
        "salidas": {nombre: {"ruta": ruta, "sha256": sha256(ruta)}
                    for nombre, ruta in (("flujos_etiquetados", ruta_flujos),
                                         ("metrics", ruta_metrics))},
    }
    with open(os.path.join(salida, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    return manifest


def self_test() -> None:
    with tempfile.TemporaryDirectory() as d:
        flujos_csv = os.path.join(d, "flujos.csv")
        gt = os.path.join(d, "ground_truth.jsonl")
        decisiones = os.path.join(d, "decisiones.jsonl")
        config_path = os.path.join(d, "config.json")
        with open(flujos_csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "ts", "src_ip", "dst_ip"])
            for i in range(100):
                src = "10.20.0.66" if i < 5 else "10.20.0.11"
                w.writerow([f"f{i:03d}", 1000 + i, src, "10.20.0.200"])
        with open(gt, "w") as f:
            f.write(json.dumps({"ts_inicio": 1000, "ts_fin": 1004,
                                "ataque": "escaneo", "variante": "default",
                                "objetivo_ip": "10.20.0.200"}) + "\n")
        with open(decisiones, "w") as f:
            for i in range(3):  # TP: tres de los cinco ataques detectados
                f.write(json.dumps({"src_ip": "10.20.0.66", "ts": 1000 + i}) + "\n")
            f.write(json.dumps({"src_ip": "10.20.0.11", "ts": 1005}) + "\n")  # FP
        with open(config_path, "w") as f:
            json.dump({"tolerancia_s": TOLERANCIA_S, "semilla": 20261120}, f)

        with open(config_path) as f:
            config = json.load(f)
        man = corrida(flujos_csv, gt, os.path.join(d, "salida"),
                      decisiones, config, config["tolerancia_s"])
        assert man["resultado"]["precision"] == 0.75
        assert man["resultado"]["recall"] == 0.6
        assert man["resultado"]["f1"] == 0.666667
        assert man["resultado"]["fpr"] == 0.010526
        assert man["entradas"]["flujos"]["sha256"] == sha256(flujos_csv)
        assert os.path.isfile(os.path.join(d, "salida", "manifest.json"))
    print("run self-test OK")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--flujos")
    ap.add_argument("--ground-truth")
    ap.add_argument("--decisiones")
    ap.add_argument("--salida")
    ap.add_argument("--config", help="JSON con la configuración de la corrida")
    ap.add_argument("--tolerancia", type=float, default=TOLERANCIA_S)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return 0
    if not all((args.flujos, args.ground_truth, args.salida)):
        ap.error("--flujos, --ground-truth y --salida son obligatorios (o --self-test)")
    config = {}
    if args.config:
        with open(args.config) as f:
            config = json.load(f)
    man = corrida(args.flujos, args.ground_truth, args.salida,
                  args.decisiones, config, args.tolerancia)
    print(json.dumps(man, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
