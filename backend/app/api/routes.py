
import logging

import networkx as nx
from fastapi import APIRouter, HTTPException, Query

from ..config import settings
from ..services.geo import distance_m
from ..services.road_graph import get_graph
from ..services.routing_service import calculate_routes
from ..services.weather_service import next_hour_rain
from ..database.repositories import (
    list_active_reports,
    list_active_road_risks
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/config")
def config():
    return {
        "center": list(settings.center),
        "hotspots": []
    }


@router.get("/rain")
async def rain():
    try:
        return await next_hour_rain()
    except Exception as exc:
        logger.exception("Weather service failed")
        raise HTTPException(
            503,
            f"Weather service unavailable: {type(exc).__name__}"
        )


@router.get("/route")
async def route(
    start_lat: float,
    start_lon: float,
    end_lat: float,
    end_lon: float,
    rain_mm: float | None = Query(None, ge=0, le=300)
):
    for lat, lon in (
        (start_lat, start_lon),
        (end_lat, end_lon)
    ):
        if distance_m(lat, lon, *settings.center) > settings.pilot_radius_m:
            raise HTTPException(
                400,
                "Pick points inside the Koramangala pilot area"
            )

    try:
        # Use manual rainfall only when explicitly supplied.
        if rain_mm is None:
            weather = await next_hour_rain()
            effective_rain = weather["rain_mm"]
        else:
            effective_rain = rain_mm
            weather = {
                "rain_mm": rain_mm,
                "forecast_time": None,
                "source": "Manual input",
                "period": "test override"
            }

        graph = get_graph()
        reports = list_active_reports()
        risks_by_road_id = list_active_road_risks()

        risks_by_segment = {
            prediction["segment_key"]: {
                **prediction,
                "road_id": road_id
            }
            for road_id, prediction in risks_by_road_id.items()
        }

        result = calculate_routes(
            graph=graph,
            start_lat=start_lat,
            start_lon=start_lon,
            end_lat=end_lat,
            end_lon=end_lon,
            rain_mm_h=effective_rain,
            reports=reports,
            risk_by_segment=risks_by_segment
        )

        result["weather"] = weather
        result["risk_predictions_loaded"] = len(risks_by_segment)

        return result

    except (nx.NetworkXNoPath, nx.NodeNotFound):
        raise HTTPException(
            404,
            "No connected road route found"
        )

    except Exception as exc:
        logger.exception("FloodSense routing failed")
        raise HTTPException(
            503,
            f"Routing service unavailable: {type(exc).__name__}"
        )
