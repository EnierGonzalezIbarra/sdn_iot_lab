"""Variantes del catálogo de ataques (tarea C4).

Cada variante re-exporta su factor desde `attacks/attacks.py` (fuente única de
verdad: `FACTORES`); aquí no se duplica lógica ni valores. 'reducida' y 'lenta'
comparten factor 0.3 pero actúan sobre dimensiones distintas del ataque (ver
`attacks/catalog.md`): 'reducida' baja la tasa con jitter para generar menos
alertas; 'lenta' alarga el escaneo para tener menos paquetes por ventana de
detección.
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from attacks.attacks import FACTORES  # noqa: E402

FACTOR_DEFAULT = FACTORES["default"]
FACTOR_REDUCIDA = FACTORES["reducida"]
FACTOR_LENTA = FACTORES["lenta"]

__all__ = ["FACTORES", "FACTOR_DEFAULT", "FACTOR_REDUCIDA", "FACTOR_LENTA"]
