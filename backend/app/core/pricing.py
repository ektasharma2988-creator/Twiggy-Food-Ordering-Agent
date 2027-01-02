"""Delivery fee by distance, and GST on the food. Change the rates with env vars."""
import math
import os


def _setting(name, default):
    return float(os.getenv(name) or default)


def delivery_fee(distance_km) -> float:
    """The base fee also applies when the distance is not known."""
    base = _setting("DELIVERY_BASE_FEE", 25)
    extra = max(0.0, (distance_km or 0) - _setting("DELIVERY_BASE_KM", 2))
    return round(base + _setting("DELIVERY_PER_KM", 8) * math.ceil(extra), 2)


def gst(subtotal) -> float:
    return round(subtotal * _setting("GST_PERCENT", 5) / 100, 2)
