"""B8: detector sobre contadores OpenFlow. Re-exporta ``sensor/ofstats.py``."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sensor.ofstats import OfstatsDetector  # noqa: E402

__all__ = ["OfstatsDetector"]
