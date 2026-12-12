#!/usr/bin/env python3
"""Entrenamiento v0 (T10-lite): regresión softmax en numpy, 10 semillas,
división por captura, macro-F1/recall/FPR y latencia de inferencia por lote.

La división por captura es FIJA entre semillas: solo cambia la inicialización y
el orden de los datos — aísla la varianza de entrenamiento, como exige T10."""
import argparse
import json
import os
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CAMPOS = ["duracion_s", "bytes", "paquetes", "iat_medio_ms", "syn_rate", "dport"]
CAPTURAS_TRAIN = [f"c{i:02d}" for i in range(1, 7)]
CAPTURAS_VAL = [f"c{i:02d}" for i in range(7, 9)]
CAPTURAS_TEST = [f"c{i:02d}" for i in range(9, 11)]


def cargar(ruta: str):
    data = np.genfromtxt(ruta, delimiter=",", names=True, dtype=None, encoding="utf-8")
    X = np.column_stack([data[c] for c in CAMPOS]).astype(float)
    clases = sorted(set(data["etiqueta"]))
    y = np.array([clases.index(e) for e in data["etiqueta"]])
    caps = data["captura"]
    return X, y, clases, caps


def entrenar(X, y, clases, semilla: int, epocas=300, lr=0.05):
    rng = np.random.default_rng(semilla)
    mu, sigma = X.mean(0), X.std(0) + 1e-9
    Xn = (X - mu) / sigma
    X1 = np.hstack([Xn, np.ones((Xn.shape[0], 1))])
    W = np.zeros((X1.shape[1], len(clases)))
    idx = np.arange(len(y))
    for _ in range(epocas):
        rng.shuffle(idx)
        for i in idx:
            logits = X1[i] @ W
            logits -= logits.max()
            p = np.exp(logits) / np.exp(logits).sum()
            grad = np.outer(X1[i], p)
            grad[:, y[i]] -= X1[i]
            W -= lr * grad
    return {"W": W, "mu": mu, "sigma": sigma, "clases": clases}


def evaluar(modelo, X, y):
    from inference import predecir
    p_nombres = predecir(modelo, X)
    lista_clases = list(modelo["clases"])
    p = np.array([lista_clases.index(x) for x in p_nombres])
    n_clases = len(modelo["clases"])
    recalls, f1s = [], []
    fp = 0
    normal_idx = modelo["clases"].index("normal")
    for c in range(n_clases):
        tp = int(((p == c) & (y == c)).sum())
        fn = int(((p != c) & (y == c)).sum())
        fp_c = int(((p == c) & (y != c)).sum())
        prec = tp / (tp + fp_c) if tp + fp_c else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        recalls.append(rec)
        f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    fp = int(((p != normal_idx) & (y == normal_idx)).sum())
    n_normal = int((y == normal_idx).sum())
    return {"macro_f1": round(float(np.mean(f1s)), 4),
            "recalls": {c: round(r, 4) for c, r in zip(modelo["clases"], recalls)},
            "fpr": round(fp / n_normal, 4) if n_normal else 0.0}


def latencia(modelo, X, lote: int, n_infer=200) -> float:
    from inference import predecir
    muestras = []
    for _ in range(n_infer):
        sub = X[np.random.randint(0, len(X), size=lote)] if len(X) else X[:1]
        t0 = time.monotonic()
        predecir(modelo, sub)
        muestras.append((time.monotonic() - t0) * 1000)
    return float(np.percentile(muestras, 95))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default=os.path.join(ROOT, "data/lab_v0/dataset.csv"))
    ap.add_argument("--semillas", type=int, default=10)
    ap.add_argument("--modelos", default=os.path.join(ROOT, "models/v0"))
    ap.add_argument("--n-infer", type=int, default=200)
    args = ap.parse_args()
    os.makedirs(args.modelos, exist_ok=True)

    X, y, clases, caps = cargar(args.dataset)
    m_train = np.isin(caps, CAPTURAS_TRAIN)
    m_test = np.isin(caps, CAPTURAS_TEST)
    print(json.dumps({"dataset": {"total": len(y), "clases": clases,
                                  "train": int(m_train.sum()), "test": int(m_test.sum())}}), flush=True)

    for k in range(1, args.semillas + 1):
        modelo = entrenar(X[m_train], y[m_train], clases, semilla=20261120 * 100 + k)
        met = evaluar(modelo, X[m_test], y[m_test])
        lat = {l: round(latencia(modelo, X, l, args.n_infer), 3) for l in (1, 100, 1000)}
        np.savez(os.path.join(args.modelos, f"seed{k:02d}.npz"), **modelo)
        print(json.dumps({"seed": k, **met, "lat_p95_ms": lat}), flush=True)


if __name__ == "__main__":
    main()
