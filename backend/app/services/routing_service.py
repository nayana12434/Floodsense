import networkx as nx
import osmnx as ox
from .geo import distance_m
from .risk_service import get_risk
from ..config import settings

def _edge_length(edges):
    return min(float(data.get("length", 1.0)) for data in edges.values())

def _report_affects_edge(u, v, graph, report):
    a, b = graph.nodes[u], graph.nodes[v]
    mid_lat, mid_lon = (a["y"]+b["y"])/2, (a["x"]+b["x"])/2
    return min(distance_m(report["lat"], report["lon"], lat, lon)
               for lat, lon in ((a["y"],a["x"]),(mid_lat,mid_lon),(b["y"],b["x"]))) <= settings.report_confirmation_radius_m

def _weight_factory(graph, rain_mm_h, reports):
    def weight(u, v, edges):
        a, b = graph.nodes[u], graph.nodes[v]
        lat, lon = (a["y"]+b["y"])/2, (a["x"]+b["x"])/2
        risk = get_risk(lat, lon, rain_mm_h)
        for report in reports:
            if _report_affects_edge(u, v, graph, report):
                if report["confirmations"] >= settings.report_confirmation_threshold:
                    return None
                risk = max(risk, 0.55)
        return _edge_length(edges) * (1 + settings.routing_risk_weight * risk)
    return weight

def _describe(graph, path, rain_mm_h, reports):
    coords = [[float(graph.nodes[n]["y"]), float(graph.nodes[n]["x"])] for n in path]
    length = sum(_edge_length(graph[u][v]) for u, v in zip(path, path[1:]))
    risks = []
    for lat, lon in coords:
        risk = get_risk(lat, lon, rain_mm_h)
        for r in reports:
            if distance_m(lat, lon, r["lat"], r["lon"]) <= settings.report_confirmation_radius_m:
                risk = max(risk, 0.55 if r["confirmations"] < settings.report_confirmation_threshold else 1.0)
        risks.append(risk)
    return {"coords": coords, "length_m": round(length), "max_risk": round(max(risks, default=0), 2),
            "risk_label": "lower risk" if max(risks, default=0) < 0.7 else "elevated risk"}

def calculate_routes(graph, start_lat, start_lon, end_lat, end_lon, rain_mm_h, reports):
    start = ox.distance.nearest_nodes(graph, X=start_lon, Y=start_lat)
    end = ox.distance.nearest_nodes(graph, X=end_lon, Y=end_lat)
    normal_path = nx.shortest_path(graph, start, end, weight="length")
    safer_path = None
    try:
        safer_path = nx.shortest_path(graph, start, end, weight=_weight_factory(graph, rain_mm_h, reports))
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        pass
    return {"normal": _describe(graph, normal_path, rain_mm_h, reports),
            "safer": _describe(graph, safer_path, rain_mm_h, reports) if safer_path else None}
