"""T10: entrenamiento con 10 semillas (división por captura fija) y latencia de
inferencia por tamaño de lote. Dataset sintético v0 congelado."""
import json
import os
import subprocess
import sys

sys.path.insert(0, ROOT)
USA_LABORATORIO = False

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATASET = os.path.join(ROOT, "data/lab_v0/dataset.csv")
MODELOS = os.path.join(ROOT, "models/v0")


def run(ctx):
    semillas = ctx.perfil("semillas", 10)
    n_infer = ctx.perfil("n_infer", 200)
    if not os.path.exists(DATASET):
        raise RuntimeError(f"dataset no encontrado: {DATASET}")
    ctx.condicion_actual = "entrenamiento"
    ctx.medir()
    out = subprocess.run([os.path.join(ROOT, ".venv/bin/python"),
                          os.path.join(ROOT, "ml/train.py"),
                          "--dataset", DATASET, "--semillas", str(semillas),
                          "--modelos", MODELOS, "--n-infer", str(n_infer)],
                         capture_output=True, text=True, timeout=900)
    if out.returncode != 0:
        raise RuntimeError(f"entrenamiento falló: {out.stderr[-300:]}")
    for linea in out.stdout.splitlines():
        try:
            fila = json.loads(linea)
        except Exception:
            continue
        if "dataset" in fila:
            ctx.metrica("n_flujos", fila["dataset"]["total"], "conteo", condicion="dataset")
            ctx.raw("dataset", [fila["dataset"]])
            continue
        k = fila.get("seed")
        if k is None:
            continue
        ctx.metrica("macro_f1", fila["macro_f1"], "adimensional")
        ctx.metrica("fpr", fila["fpr"], "adimensional")
        for clase, rec in fila["recalls"].items():
            ctx.metrica("recall_clase", rec, "adimensional", condicion=f"clase={clase}")
        for lote, lat in fila["lat_p95_ms"].items():
            ctx.metrica("lat_p95", lat, "ms", condicion=f"lote={lote}")
        ctx.raw("semilla", [{"seed": k, "macro_f1": fila["macro_f1"], "fpr": fila["fpr"],
                             "lat": json.dumps(fila["lat_p95_ms"])}])


def evaluar(ctx):
    v = {}
    f1 = [r["valor"] for r in ctx.rows if r["metrica"] == "macro_f1" and r["estado"] == "ok"]
    if f1:
        import statistics
        med = statistics.median(f1)
        v["macro_f1 mediana ≥ 0,90 (propuesto)"] = True if med >= 0.90 else f"mediana={med}"
    for clase in {r["condicion"] for r in ctx.rows if r["metrica"] == "recall_clase"}:
        if clase == "clase=normal":
            continue
        vals = [r["valor"] for r in ctx.rows if r["metrica"] == "recall_clase"
                and r["condicion"] == clase and r["estado"] == "ok"]
        if vals:
            import statistics
            med = statistics.median(vals)
            v[f"recall mediano ≥ 0,90 en {clase} (propuesto)"] = True if med >= 0.90 else f"mediana={med}"
    fpr = [r["valor"] for r in ctx.rows if r["metrica"] == "fpr" and r["estado"] == "ok"]
    if fpr:
        import statistics
        med = statistics.median(fpr)
        v["fpr mediana ≤ 0,10 (propuesto) y siempre reportado"] = True if med <= 0.10 else f"mediana={med}"
    return v
