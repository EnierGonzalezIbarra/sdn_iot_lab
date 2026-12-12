"""A8: correlación de alertas. Re-exporta ``sensor/correlate.py``."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sensor.correlate import SIDS, VENTANA_S, correlar, flush  # noqa: E402

__all__ = ["SIDS", "VENTANA_S", "correlar", "flush"]
