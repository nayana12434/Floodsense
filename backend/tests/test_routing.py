import networkx as nx
from app.services.routing_service import calculate_routes

def graph_fixture():
    g = nx.MultiDiGraph()
    g.graph["crs"] = "EPSG:4326"
    for n, y, x in [(1,12.9352,77.6245),(2,12.9352,77.6255),
                    (3,12.9360,77.6250),(4,12.9352,77.6260)]:
        g.add_node(n, y=y, x=x)
    g.add_edge(1,2,length=100); g.add_edge(2,4,length=100)
    g.add_edge(1,3,length=180); g.add_edge(3,4,length=180)
    return g

def test_returns_both_route_shapes():
    result = calculate_routes(graph_fixture(),12.9352,77.6245,12.9352,77.6260,0,[])
    assert result["normal"]["length_m"] == 200
    assert result["safer"] is not None
    assert len(result["normal"]["coords"]) >= 2

def test_confirmed_flood_closure_reroutes():
    # Report near the middle of the direct route; confirmed threshold defaults to 2.
    reports=[{"lat":12.9352,"lon":77.6250,"confirmations":2}]
    result=calculate_routes(graph_fixture(),12.9352,77.6245,12.9352,77.6260,0,reports)
    assert result["safer"]["length_m"] >= result["normal"]["length_m"]
