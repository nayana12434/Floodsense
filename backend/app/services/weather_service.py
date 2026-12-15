import time
import httpx
from ..config import settings

_cache = {"at": 0.0, "value": None}

async def next_hour_rain():
    now = time.monotonic()
    if _cache["value"] is not None and now - _cache["at"] < settings.weather_cache_seconds:
        return _cache["value"]
    params = {
        "latitude": settings.pilot_lat, "longitude": settings.pilot_lon,
        "hourly": "precipitation", "forecast_days": 1,
        "timezone": "auto"
    }
    async with httpx.AsyncClient(timeout=12) as client:
        response = await client.get("https://api.open-meteo.com/v1/forecast", params=params)
        response.raise_for_status()
        payload = response.json()
    times = payload.get("hourly", {}).get("time", [])
    rain = payload.get("hourly", {}).get("precipitation", [])
    if not rain:
        raise RuntimeError("Weather provider returned no hourly precipitation")
    # Open-Meteo hourly precipitation is mm accumulated during the hour.
    value = {"rain_mm": float(rain[0]), "forecast_time": times[0] if times else None,
             "source": "Open-Meteo", "period": "hourly"}
    _cache.update(at=now, value=value)
    return value
