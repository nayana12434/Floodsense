from .geo import distance_m

def get_risk(lat: float, lon: float, rain_mm_h: float, elevation_m: float | None = None) -> float:
    """Conservative baseline score (0..1), not a trained flood probability.
    Person 2 can replace this adapter with validated model inference.
    Without elevation or labelled flood data the score only reflects rainfall.
    """
    rain_component = min(max(rain_mm_h, 0.0) / 50.0, 1.0)
    elevation_component = 0.0
    if elevation_m is not None:
        # Placeholder-free neutral normalization is intentionally avoided:
        # absolute elevation alone is not a valid local flood predictor.
        elevation_component = 0.0
    return round(min(1.0, rain_component * 0.65 + elevation_component), 4)

def get_risk_for_road(road_id: str, lat: float, lon: float, at_time: str, rain_mm_h: float) -> float:
    """Stable integration contract for Person 2; returns a 0..1 risk score."""
    return get_risk(lat, lon, rain_mm_h)
