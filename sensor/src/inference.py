"""B5: inferencia. Re-exporta ``ml/inference.py``.

Importación diferida por el mismo motivo que en ``preprocess.py``: numpy es
opcional en el entorno de pruebas sin laboratorio.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

__all__ = ["cargar", "predecir", "probabilidades"]


def __getattr__(nombre: str):
    if nombre not in __all__:
        raise AttributeError(nombre)
    from ml import inference
    return getattr(inference, nombre)
