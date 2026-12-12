"""Variante 'lenta' (C4): escaneo más largo, menos paquetes por ventana.

El factor vive en `attacks/attacks.py:FACTORES`; este módulo solo lo
re-exporta. Alarga la ventana efectiva del escaneo para repartir los paquetes
entre más ventanas de detección (criterio C4; se mide en T12).
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from attacks.attacks import FACTORES  # noqa: E402

FACTOR = FACTORES["lenta"]
