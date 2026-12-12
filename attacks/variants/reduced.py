"""Variante 'reducida' (C4): tasa escalada a ~30 % con jitter.

El factor vive en `attacks/attacks.py:FACTORES`; este módulo solo lo
re-exporta para que el catálogo y las corridas tengan un punto de import
explícito. Efecto esperado: menos alertas de Suricata que la variante
'default' (criterio C4; se mide en T12).
"""
import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from attacks.attacks import FACTORES  # noqa: E402

FACTOR = FACTORES["reducida"]
