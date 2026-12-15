from pathlib import Path
import osmnx as ox
from ..config import settings

_graph = None

def get_graph():
    global _graph
    if _graph is not None:
        return _graph
    cache_dir = Path(settings.graph_cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache = cache_dir / "koramangala_drive.graphml"
    if cache.exists():
        _graph = ox.load_graphml(cache)
    else:
        _graph = ox.graph_from_point(settings.center, dist=settings.pilot_radius_m,
                                     network_type="drive", simplify=True)
        ox.save_graphml(_graph, cache)
    return _graph

def clear_graph_cache():
    global _graph
    _graph = None
