
import networkx as nx

from app.services.routing_service import calculate_routes


def graph_fixture():
    g = nx.MultiDiGraph()
    g.graph["crs"] = "EPSG:4326"

    nodes = [
        (1, 12.9352, 77.6240),
        (2, 12.9352, 77.6250),
        (3, 12.9375, 77.6250),
        (4, 12.9352, 77.6260),
    ]

    for node, lat, lon in nodes:
        g.add_node(node, y=lat, x=lon)

    # Direct route: 1 -> 2 -> 4 (200 metres)
    g.add_edge(1, 2, length=100)
    g.add_edge(2, 4, length=100)

    # Alternative route: 1 -> 3 -> 4 (360 metres)
    g.add_edge(1, 3, length=180)
    g.add_edge(3, 4, length=180)

    return g


def test_returns_both_route_shapes():
    result = calculate_routes(
        graph_fixture(),
        12.9352, 77.6240,
        12.9352, 77.6260,
        0, []
    )

    assert result["normal"] is not None
    assert result["safer"] is not None
    assert result["normal"]["length_m"] == 200
    assert result["safer"]["length_m"] == 200


def test_confirmed_flood_closure_reroutes():
    reports = [{
        "lat": 12.9352,
        "lon": 77.6250,
        "confirmations": 2
    }]

    result = calculate_routes(
        graph_fixture(),
        12.9352, 77.6240,
        12.9352, 77.6260,
        0, reports
    )

    assert result["normal"] is not None
    assert result["normal"]["length_m"] == 200

    assert result["safer"] is not None
    assert result["safer"]["length_m"] == 360


def test_dry_route_uses_shortest_path():
    result = calculate_routes(
        graph_fixture(),
        12.9352, 77.6240,
        12.9352, 77.6260,
        0, []
    )

    assert result["safer"]["length_m"] == 200
