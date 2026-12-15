
import networkx as nx

from .geo import distance_m
from .risk_service import get_risk
from ..config import settings


def _segment_key(osm_id, u, v):
    a, b = sorted((int(u), int(v)))
    return f"osm-{int(osm_id)}-{a}-{b}"


def _report_affects_edge(u, v, graph, report):
    a = graph.nodes[u]
    b = graph.nodes[v]

    mid_lat = (a["y"] + b["y"]) / 2
    mid_lon = (a["x"] + b["x"]) / 2

    return min(
        distance_m(report["lat"], report["lon"], lat, lon)
        for lat, lon in (
            (a["y"], a["x"]),
            (mid_lat, mid_lon),
            (b["y"], b["x"])
        )
    ) <= settings.report_confirmation_radius_m


def _edge_risk(
    u, v, data, graph, rain_mm_h, reports,
    risk_by_segment, block_confirmed=True
):
    a = graph.nodes[u]
    b = graph.nodes[v]

    lat = (a["y"] + b["y"]) / 2
    lon = (a["x"] + b["x"]) / 2

    risk = get_risk(lat, lon, rain_mm_h)

    osm_id = data.get("osmid")

    if osm_id is not None:
        key = _segment_key(osm_id, u, v)
        prediction = risk_by_segment.get(key)

        if prediction and prediction["risk_score"] is not None:
            risk = max(risk, prediction["risk_score"])

    for report in reports:
        if _report_affects_edge(u, v, graph, report):
            if report["confirmations"] >= settings.report_confirmation_threshold:
                if block_confirmed:
                    return None

                risk = 1.0
            else:
                risk = max(risk, 0.55)

    return min(1.0, max(0.0, risk))


def _select_edge(
    u, v, edges, graph, rain_mm_h, reports,
    risk_by_segment, mode
):
    best = None
    best_cost = None

    for data in edges.values():
        length = float(data.get("length", 1.0))

        risk = _edge_risk(
            u, v, data, graph, rain_mm_h, reports,
            risk_by_segment,
            block_confirmed=(mode == "safer")
        )

        if risk is None:
            continue

        if mode == "normal":
            cost = length
        else:
            cost = length * (
                1 + settings.routing_risk_weight * risk
            )

        if best_cost is None or cost < best_cost:
            best_cost = cost
            best = (data, length, risk)

    return best


def _weight_factory(graph, rain_mm_h, reports, risk_by_segment):

    def weight(u, v, edges):
        selected = _select_edge(
            u, v, edges, graph, rain_mm_h, reports,
            risk_by_segment, "safer"
        )

        return selected[1] * (
            1 + settings.routing_risk_weight * selected[2]
        ) if selected else None

    return weight


def _describe(
    graph, path, rain_mm_h, reports,
    risk_by_segment, mode
):
    coords = [
        [
            float(graph.nodes[n]["y"]),
            float(graph.nodes[n]["x"])
        ]
        for n in path
    ]

    total_length = 0.0
    risks = []
    road_ids = []
    segment_ids = []

    for u, v in zip(path, path[1:]):
        selected = _select_edge(
            u, v, graph[u][v], graph,
            rain_mm_h, reports, risk_by_segment, mode
        )

        if selected is None:
            raise RuntimeError(
                f"No usable road edge found between {u} and {v}"
            )

        data, length, risk = selected
        total_length += length
        risks.append(risk)

        osm_id = data.get("osmid")

        if osm_id is None:
            road_ids.append(None)
            segment_ids.append(None)
            continue

        key = _segment_key(osm_id, u, v)
        prediction = risk_by_segment.get(key)

        segment_ids.append(key)
        road_ids.append(
            prediction["road_id"] if prediction else None
        )

    max_risk = max(risks, default=0.0)

    return {
        "coords": coords,
        "length_m": round(total_length),
        "max_risk": round(max_risk, 2),
        "risk_label": (
            "lower risk" if max_risk < 0.7
            else "elevated risk"
        ),
        "road_ids": road_ids,
        "segment_ids": segment_ids
    }


def calculate_routes(
    graph,
    start_lat,
    start_lon,
    end_lat,
    end_lon,
    rain_mm_h,
    reports,
    risk_by_segment=None
):
    risk_by_segment = risk_by_segment or {}

    start = min(
        graph.nodes,
        key=lambda node: distance_m(
            start_lat, start_lon,
            graph.nodes[node]["y"],
            graph.nodes[node]["x"]
        )
    )

    end = min(
        graph.nodes,
        key=lambda node: distance_m(
            end_lat, end_lon,
            graph.nodes[node]["y"],
            graph.nodes[node]["x"]
        )
    )

    normal_path = nx.shortest_path(
        graph, start, end, weight="length"
    )

    safer_path = None

    try:
        safer_path = nx.shortest_path(
            graph,
            start,
            end,
            weight=_weight_factory(
                graph, rain_mm_h, reports, risk_by_segment
            )
        )
    except nx.NetworkXNoPath:
        pass

    return {
        "normal": _describe(
            graph, normal_path, rain_mm_h, reports,
            risk_by_segment, "normal"
        ),
        "safer": (
            _describe(
                graph, safer_path, rain_mm_h, reports,
                risk_by_segment, "safer"
            )
            if safer_path else None
        )
    }
