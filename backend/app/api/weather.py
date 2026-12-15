from fastapi import APIRouter, HTTPException
from ..services.weather_service import next_hour_rain
router = APIRouter()
@router.get("/rain")
async def rain():
    try:
        return await next_hour_rain()
    except Exception:
        raise HTTPException(502, "Weather forecast temporarily unavailable")
