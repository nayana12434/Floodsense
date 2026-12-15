"""Person 1 owns this file."""
import networkx as nx

from .risk import distance_m, point_risk

BLOCK_RADIUS_M = 60
BLOCK_CONFIRMATIONS = 2
PENALTY = 10


def _cost(graph, rain_mm, reports):
    def weight(u, v, edges):
        a, b = graph.nodes[u], graph.nodes[v]
        lat, lon = (a["y"] + b["y"]) / 2, (a["x"] + b["x"]) / 2
        risk = point_risk(lat, lon, rain_mm)
        for r in reports:
            near = min(distance_m(p_lat, p_lon, r["lat"], r["lon"])
                       for p_lat, p_lon in ((a["y"], a["x"]), (lat, lon), (b["y"], b["x"])))
            if near <= BLOCK_RADIUS_M:
                if r["confirmations"] >= BLOCK_CONFIRMATIONS:
                    return None  # confirmed flood: road is closed
                risk = max(risk, 0.6)
        return min(e["length"] for e in edges.values()) * (1 + PENALTY * risk)
    return weight


def _describe(graph, path, rain_mm):
    coords = [[graph.nodes[n]["y"], graph.nodes[n]["x"]] for n in path]
    length = sum(min(e["length"] for e in graph[u][v].values()) for u, v in zip(path, path[1:]))
    return {"coords": coords, "length_m": round(length),
            "max_risk": round(max(point_risk(a, b, rain_mm) for a, b in coords), 2)}


def routes(graph, start, end, rain_mm, reports):
    """start and end are graph node ids."""
    normal = nx.shortest_path(graph, start, end, weight="length")
    try:
        safer = nx.shortest_path(graph, start, end, weight=_cost(graph, rain_mm, reports))
    except nx.NetworkXNoPath:
        safer = None
    return {"normal": _describe(graph, normal, rain_mm),
            "safer": _describe(graph, safer, rain_mm) if safer else None}
