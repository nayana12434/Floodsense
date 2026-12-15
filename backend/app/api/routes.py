from fastapi import APIRouter, HTTPException, Query
import networkx as nx
from ..config import settings
from ..services.geo import distance_m
from ..services.road_graph import get_graph
from ..services.routing_service import calculate_routes
from ..database.repositories import list_active_reports

router = APIRouter()

@router.get("/config")
def config():
    return {"center": list(settings.center), "hotspots": []}

@router.get("/route")
def route(start_lat: float, start_lon: float, end_lat: float, end_lon: float,
          rain_mm: float = Query(0, ge=0, le=300)):
    for lat, lon in ((start_lat, start_lon), (end_lat, end_lon)):
        if distance_m(lat, lon, *settings.center) > settings.pilot_radius_m:
            raise HTTPException(400, "Pick points inside the Koramangala pilot area")
    try:
        return calculate_routes(get_graph(), start_lat, start_lon, end_lat, end_lon,
                                rain_mm, list_active_reports())
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        raise HTTPException(404, "No connected road route found")
    except Exception as exc:
        raise HTTPException(503, f"Routing service unavailable: {type(exc).__name__}")
