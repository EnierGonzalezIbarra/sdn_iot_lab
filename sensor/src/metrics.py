"""B6: nombres de métricas del sensor. Re-exporta ``sensor/sensor.py``.

La fuente de los nombres es el dict ``contador`` de la v0; ``rules.sha256`` y
el tablero de Grafana se construyen sobre esa misma lista.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sensor.sensor import contador, metrics_server  # noqa: E402

__all__ = ["contador", "metrics_server"]
