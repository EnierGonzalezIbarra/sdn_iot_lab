"""B4: preprocesamiento de flujos. Re-exporta ``data/features.py`` (B2).

La importación es diferida: scapy no está instalado en todos los entornos y
este módulo debe poder importarse sin él (basta para enumerar los nombres).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

__all__ = ["extraer", "a_csv"]


def __getattr__(nombre: str):
    if nombre not in __all__:
        raise AttributeError(nombre)
    from data import features
    return getattr(features, nombre)
