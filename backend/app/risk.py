"""Person 2 owns this file. Rule-based risk; swap in an ML model later."""
import json
import math
from pathlib import Path

HOTSPOTS = json.loads((Path(__file__).parents[1] / "data" / "hotspots.json").read_text())


def distance_m(a_lat, a_lon, b_lat, b_lon):
    x = math.radians(b_lon - a_lon) * math.cos(math.radians((a_lat + b_lat) / 2))
    y = math.radians(b_lat - a_lat)
    return 6_371_000 * math.hypot(x, y)


def point_risk(lat, lon, rain_mm):
    """0..1. Full rain effect at 30 mm/h."""
    rain = min(max(rain_mm, 0) / 30, 1)
    vulnerability = max(
        (h["vulnerability"] for h in HOTSPOTS
         if distance_m(lat, lon, h["lat"], h["lon"]) <= h["radius_m"]),
        default=0,
    )
    return rain * vulnerability
