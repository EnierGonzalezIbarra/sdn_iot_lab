#!/usr/bin/env python3
"""C7: métricas de un escenario de juguete con respuesta calculada a mano.

Confusión de ejemplo: TP=3, FP=1, FN=2, TN=94.

    precision = 3/(3+1) = 0.75
    recall    = 3/(3+2) = 0.6
    F1        = 2*0.75*0.6/(0.75+0.6) = 0.666666...
    FPR       = 1/(1+94) = 0.010526...

Los intervalos del 95 % son de Wilson para una proporción, acotados en [0, 1],
y se redondean a 6 decimales para que la autocomprobación sea exacta.
"""
import json
import math


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de Wilson al 95 % para k aciertos sobre n pruebas."""
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    mitad = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(centro - mitad, 6), round(centro + mitad, 6))


def clasificacion(tp: int, fp: int, fn: int, tn: int) -> dict:
    """Precisión, recall, F1 y FPR de una matriz de confusión binaria."""
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": round(precision, 6), "recall": round(recall, 6),
            "f1": round(f1, 6), "fpr": round(fpr, 6)}


def evaluar(tp: int, fp: int, fn: int, tn: int) -> dict:
    """Clasificación más tasas con su IC del 95 % (detección y falso positivo)."""
    m = clasificacion(tp, fp, fn, tn)
    m["ic95_tasa_deteccion"] = wilson(tp, tp + fn)
    m["ic95_tasa_falsos_positivos"] = wilson(fp, fp + tn)
    return m


if __name__ == "__main__":
    r = evaluar(3, 1, 2, 94)
    assert r["precision"] == 0.75
    assert r["recall"] == 0.6
    assert r["f1"] == 0.666667
    assert r["fpr"] == 0.010526
    assert r["ic95_tasa_deteccion"] == (0.23072, 0.882382)
    assert r["ic95_tasa_falsos_positivos"] == (0.001861, 0.05724)
    print(json.dumps(r, sort_keys=True))
    print("metrics self-test OK")
