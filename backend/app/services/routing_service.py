
import hashlib
import networkx as nx

from .geo import distance_m
from .risk_service import get_risk
from ..config import settings


class LocationTooFarError(ValueError):
    pass


def _segment_key(osm_id, u, v):
    a, b = sorted((int(u), int(v)))
    return f"osm-{int(osm_id)}-{a}-{b}"


def _nearest_node(graph, lat, lon):
    nearest = min(
        graph.nodes,
        key=lambda node: distance_m(
            lat, lon,
            graph.nodes[node]["y"],
            graph.nodes[node]["x"]
        )
    )

    snap_distance = distance_m(
        lat, lon,
        graph.nodes[nearest]["y"],
        graph.nodes[nearest]["x"]
    )

    if snap_distance > settings.max_snap_distance_m:
        raise LocationTooFarError(
            f"Location is {round(snap_distance)} m from the nearest road. "
            f"Maximum allowed distance is {settings.max_snap_distance_m} m."
        )

    return nearest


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

        if prediction and prediction.get("risk_score") is not None:
            risk = float(prediction["risk_score"])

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

        cost = (
            length if mode == "normal"
            else length * (1 + settings.routing_risk_weight * risk)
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

        if selected is None:
            return None

        _, length, risk = selected
        return length * (1 + settings.routing_risk_weight * risk)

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

    route_signature = "|".join(
        segment_ids[i] if segment_ids[i] is not None
        else f"nodes-{path[i]}-{path[i + 1]}"
        for i in range(len(path) - 1)
    )

    route_hash = hashlib.sha256(
        route_signature.encode("utf-8")
    ).hexdigest()[:16]

    return {
        "route_id": f"route-{route_hash}",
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

    start = _nearest_node(graph, start_lat, start_lon)
    end = _nearest_node(graph, end_lat, end_lon)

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
