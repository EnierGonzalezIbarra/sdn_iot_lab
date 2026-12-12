"""Inferencia v0: regresión softmax en numpy cargada desde un .npz del modelo."""
import numpy as np


def cargar(ruta: str) -> dict:
    d = np.load(ruta, allow_pickle=True)
    return {"W": d["W"], "mu": d["mu"], "sigma": d["sigma"], "clases": list(d["clases"])}


def predecir(modelo: dict, X: np.ndarray) -> np.ndarray:
    Xn = (X - modelo["mu"]) / modelo["sigma"]
    X1 = np.hstack([Xn, np.ones((Xn.shape[0], 1))])
    logits = X1 @ modelo["W"]
    return np.asarray(modelo["clases"])[np.argmax(logits, axis=1)]


def probabilidades(modelo: dict, X: np.ndarray) -> np.ndarray:
    Xn = (X - modelo["mu"]) / modelo["sigma"]
    X1 = np.hstack([Xn, np.ones((Xn.shape[0], 1))])
    e = np.exp(modelo["W"].T @ X1.T if False else X1 @ modelo["W"])
    e -= e.max(axis=1, keepdims=True)
    return np.exp(e) / np.exp(e).sum(axis=1, keepdims=True)
