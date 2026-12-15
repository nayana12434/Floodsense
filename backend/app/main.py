from functools import lru_cache
from pathlib import Path

import httpx
import networkx as nx
import osmnx as ox
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from . import reports, routing
from .config import CENTER, RADIUS_M
from .risk import HOTSPOTS, distance_m

app = FastAPI(title="FloodSense")
CACHE = Path(__file__).parents[1] / "data" / "roads.graphml"


@lru_cache
def graph():
    if CACHE.exists():
        return ox.load_graphml(CACHE)
    g = ox.graph_from_point(CENTER, dist=RADIUS_M, network_type="drive")
    ox.save_graphml(g, CACHE)
    return g


class Point(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


@app.get("/api/config")
def config():
    return {"center": CENTER, "hotspots": HOTSPOTS}


@app.get("/api/rain")
def rain():
    try:
        r = httpx.get("https://api.open-meteo.com/v1/forecast", timeout=10,
                      params={"latitude": CENTER[0], "longitude": CENTER[1], "current": "precipitation"})
        r.raise_for_status()
        current = r.json()["current"]
        # value covers the last `interval` seconds; convert to mm per hour
        return {"rain_mm": current["precipitation"] * 3600 / current["interval"]}
    except (httpx.HTTPError, KeyError):
        raise HTTPException(502, "Weather service unavailable")


@app.get("/api/route")
def route(start_lat: float, start_lon: float, end_lat: float, end_lon: float,
          rain_mm: float = Query(0, ge=0, le=300)):
    for lat, lon in ((start_lat, start_lon), (end_lat, end_lon)):
        if distance_m(lat, lon, *CENTER) > RADIUS_M:
            raise HTTPException(400, "Pick points inside the pilot area")
    g = graph()
    start = ox.distance.nearest_nodes(g, start_lon, start_lat)
    end = ox.distance.nearest_nodes(g, end_lon, end_lat)
    try:
        return routing.routes(g, start, end, rain_mm, reports.active())
    except nx.NetworkXNoPath:
        raise HTTPException(404, "No road connects these points")


@app.get("/api/reports")
def list_reports():
    return reports.active()


@app.post("/api/reports")
def add_report(p: Point):
    return {"id": reports.add(p.lat, p.lon)}


@app.post("/api/reports/{report_id}/confirm")
def confirm_report(report_id: int):
    if not reports.confirm(report_id):
        raise HTTPException(404, "Report not found or expired")
    return {"ok": True}
