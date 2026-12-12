"""A7: lector incremental de EVE. Re-exporta ``sensor/eve_feed.py``."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sensor.eve_feed import EveFeed  # noqa: E402

__all__ = ["EveFeed"]
