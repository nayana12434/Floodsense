import networkx as nx

from app.routing import routes


def make_graph():
    g = nx.MultiDiGraph()
    for n, y, x in [(1, 0, 0), (2, 0, 0.01), (3, 0.01, 0.01), (4, 0, 0.02)]:
        g.add_node(n, y=y, x=x)
    for u, v, length in [(1, 2, 1000), (2, 4, 1000), (1, 3, 1500), (3, 4, 1500)]:
        g.add_edge(u, v, length=length)
    return g


def test_confirmed_report_reroutes():
    report = {"lat": 0, "lon": 0.01, "confirmations": 2}
    result = routes(make_graph(), 1, 4, 0, [report])
    assert result["normal"]["length_m"] == 2000
    assert result["safer"]["length_m"] == 3000


def test_dry_road_uses_shortest():
    assert routes(make_graph(), 1, 4, 0, [])["safer"]["length_m"] == 2000
