
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx

from ..config import settings

_cache = {"at": 0.0, "value": None}


async def next_hour_rain():
    """Return the next available hourly precipitation forecast."""

    now_monotonic = time.monotonic()

    if (
        _cache["value"] is not None
        and now_monotonic - _cache["at"] < settings.weather_cache_seconds
    ):
        return _cache["value"]

    params = {
        "latitude": settings.pilot_lat,
        "longitude": settings.pilot_lon,
        "hourly": "precipitation",
        "forecast_days": 2,
        "timezone": "auto"
    }

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params=params
        )
        response.raise_for_status()
        payload = response.json()

    hourly = payload.get("hourly", {})
    times = hourly.get("time", [])
    rain_values = hourly.get("precipitation", [])

    if not times or not rain_values or len(times) != len(rain_values):
        raise RuntimeError(
            "Open-Meteo returned invalid hourly precipitation data."
        )

    timezone_name = payload.get("timezone", "UTC")
    local_timezone = ZoneInfo(timezone_name)
    local_now = datetime.now(local_timezone)

    selected = None

    for forecast_time, precipitation in zip(times, rain_values):
        forecast_datetime = datetime.fromisoformat(forecast_time)

        if forecast_datetime.tzinfo is None:
            forecast_datetime = forecast_datetime.replace(
                tzinfo=local_timezone
            )

        if forecast_datetime > local_now:
            selected = (forecast_time, precipitation)
            break

    if selected is None:
        raise RuntimeError(
            "No upcoming hourly precipitation forecast is available."
        )

    forecast_time, precipitation = selected

    value = {
        "rain_mm": float(precipitation or 0.0),
        "forecast_time": forecast_time,
        "source": "Open-Meteo",
        "period": "hourly"
    }

    _cache.update(
        at=now_monotonic,
        value=value
    )

    return value
