
import json
import math
import logging
from pathlib import Path

import httpx
import networkx as nx

from ..config import settings


logger = logging.getLogger(__name__)

_graph = None

OVERPASS_URLS = [
    "https://overpass.private.coffee/api/interpreter",
    "https://ovp.dresel.systems/api-as/interpreter",
]

DRIVABLE_ROADS = (
    "motorway|trunk|primary|secondary|tertiary|"
    "unclassified|residential|living_street|service"
)


def _distance_m(lat1, lon1, lat2, lon2):
    """Calculate distance between two coordinates in metres."""
    radius = 6371000

    lat1, lon1, lat2, lon2 = map(
        math.radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    a = max(0.0, min(1.0, a))

    return 2 * radius * math.asin(math.sqrt(a))


def _download_roads():
    lat, lon = settings.center

    query = f"""
    [out:json][timeout:60];
    way(around:{settings.pilot_radius_m},{lat},{lon})
    ["highway"~"^({DRIVABLE_ROADS})$"];
    (._;>;);
    out body;
    """

    last_error = None

    headers = {
        "User-Agent": "FloodSense/1.0 (waterlogging-aware routing project)",
        "Accept": "application/json",
    }

    for url in OVERPASS_URLS:
        try:
            logger.info("Downloading road data from %s", url)

            response = httpx.post(
                url,
                data={"data": query},
                headers=headers,
                timeout=120,
                follow_redirects=True,
            )

            logger.info("Overpass HTTP status: %s", response.status_code)
            logger.info(
                "Overpass content type: %s",
                response.headers.get("content-type")
            )

            response.raise_for_status()

            if not response.text.strip():
                raise RuntimeError("Overpass returned an empty response")

            try:
                data = response.json()
            except ValueError:
                raise RuntimeError(
                    "Overpass returned non-JSON data. "
                    f"Response preview: {response.text[:300]}"
                )

            if "elements" not in data:
                raise RuntimeError(
                    "Overpass response does not contain an elements field"
                )

            logger.info(
                "Downloaded %s OpenStreetMap elements",
                len(data["elements"])
            )

            return data

        except Exception as exc:
            last_error = exc
            logger.exception("Overpass request failed at %s", url)

    raise RuntimeError(
        f"Unable to download OpenStreetMap roads: {last_error}"
    )


def _build_graph(data):
    graph = nx.MultiDiGraph()
    graph.graph["crs"] = "EPSG:4326"

    nodes = {}
    ways = []

    for element in data.get("elements", []):
        if element["type"] == "node":
            nodes[element["id"]] = element

        elif element["type"] == "way":
            ways.append(element)

    for way in ways:
        tags = way.get("tags", {})
        road_nodes = way.get("nodes", [])

        if len(road_nodes) < 2:
            continue

        for node_id in road_nodes:
            node = nodes.get(node_id)

            if node is not None:
                graph.add_node(
                    node_id,
                    y=node["lat"],
                    x=node["lon"]
                )

        oneway = tags.get("oneway", "").lower()

        if oneway == "-1":
            road_nodes = list(reversed(road_nodes))
            bidirectional = False

        elif (
            oneway in ("yes", "1", "true")
            or tags.get("junction") == "roundabout"
        ):
            bidirectional = False

        else:
            bidirectional = True

        for u, v in zip(road_nodes[:-1], road_nodes[1:]):
            if u not in graph or v not in graph:
                continue

            node_u = nodes[u]
            node_v = nodes[v]

            length = _distance_m(
                node_u["lat"],
                node_u["lon"],
                node_v["lat"],
                node_v["lon"]
            )

            attributes = {
                "length": length,
                "osmid": way["id"],
                "highway": tags.get("highway", "unknown"),
                "name": tags.get("name", "Unnamed road"),
            }

            graph.add_edge(u, v, **attributes)

            if bidirectional:
                graph.add_edge(v, u, **attributes)

    if graph.number_of_nodes() == 0:
        raise RuntimeError(
            "OpenStreetMap returned no usable road nodes."
        )

    if graph.number_of_edges() == 0:
        raise RuntimeError(
            "No usable road segments were created."
        )

    logger.info(
        "Road graph created: %s nodes, %s edges",
        graph.number_of_nodes(),
        graph.number_of_edges()
    )

    return graph


def _save_graph(graph, cache):
    data = {
        "nodes": [
            {
                "id": node,
                "x": attrs["x"],
                "y": attrs["y"]
            }
            for node, attrs in graph.nodes(data=True)
        ],
        "edges": [
            {
                "u": u,
                "v": v,
                **attrs
            }
            for u, v, attrs in graph.edges(data=True)
        ]
    }

    cache.write_text(
        json.dumps(data),
        encoding="utf-8"
    )


def _load_graph(cache):
    data = json.loads(
        cache.read_text(encoding="utf-8")
    )

    graph = nx.MultiDiGraph()
    graph.graph["crs"] = "EPSG:4326"

    for node in data["nodes"]:
        graph.add_node(
            node["id"],
            x=node["x"],
            y=node["y"]
        )

    for edge in data["edges"]:
        attributes = {
            key: value
            for key, value in edge.items()
            if key not in ("u", "v")
        }

        graph.add_edge(
            edge["u"],
            edge["v"],
            **attributes
        )

    return graph


def get_graph():
    global _graph

    if _graph is not None:
        return _graph

    cache_dir = Path(settings.graph_cache_dir)
    cache = cache_dir / "koramangala_drive.json"

    if cache.is_file():
        try:
            cached_graph = _load_graph(cache)

            if cached_graph.number_of_edges() > 0:
                _graph = cached_graph
                logger.info("Loaded bundled road graph")
                return _graph

            raise RuntimeError("The bundled road graph contains no edges")

        except Exception as exc:
            logger.exception("Bundled road graph could not be loaded")
            if settings.app_env.strip().lower() == "production":
                raise RuntimeError(
                    "The bundled Koramangala road graph is invalid. "
                    "Redeploy with data/graphs/koramangala_drive.json."
                ) from exc

    if settings.app_env.strip().lower() == "production":
        raise RuntimeError(
            "The bundled Koramangala road graph is missing. "
            "Include data/graphs/koramangala_drive.json in the deployment."
        )

    cache_dir.mkdir(parents=True, exist_ok=True)
    data = _download_roads()
    _graph = _build_graph(data)
    _save_graph(_graph, cache)
    return _graph


def clear_graph_cache():
    global _graph
    _graph = None
