
import csv
import json
from pathlib import Path
from collections import defaultdict

SOURCE = Path("data/graphs/koramangala_drive.json")
OUTPUT = Path("data/exports")

def export_roads():
    if not SOURCE.exists():
        raise FileNotFoundError(f"Road graph not found: {SOURCE}")

    OUTPUT.mkdir(parents=True, exist_ok=True)

    with SOURCE.open("r", encoding="utf-8") as file:
        graph = json.load(file)

    nodes = {
        node["id"]: node
        for node in graph["nodes"]
    }

    # Group forward/reverse directed edges into
    # one physical road segment.
    segments = {}

    for edge in graph["edges"]:
        u = edge["u"]
        v = edge["v"]
        osm_id = edge["osmid"]

        key = (osm_id, min(u, v), max(u, v))

        if key not in segments:
            segments[key] = {
                "osm_way_id": osm_id,
                "node_a": min(u, v),
                "node_b": max(u, v),
                "length_m": float(edge["length"]),
                "name": edge.get("name", "Unnamed road"),
                "highway": edge.get("highway", "unknown"),
                "a_to_b": False,
                "b_to_a": False,
            }

        segment = segments[key]

        if u == segment["node_a"]:
            segment["a_to_b"] = True
        else:
            segment["b_to_a"] = True

    features = []
    csv_rows = []

    for segment in segments.values():
        a = segment["node_a"]
        b = segment["node_b"]

        node_a = nodes[a]
        node_b = nodes[b]

        segment_id = (
            f"osm-{segment['osm_way_id']}-{a}-{b}"
        )

        coordinates = [
            [node_a["x"], node_a["y"]],
            [node_b["x"], node_b["y"]]
        ]

        properties = {
            "segment_id": segment_id,
            "osm_way_id": segment["osm_way_id"],
            "node_a": a,
            "node_b": b,
            "name": segment["name"],
            "highway": segment["highway"],
            "length_m": round(segment["length_m"], 2),
            "a_to_b": segment["a_to_b"],
            "b_to_a": segment["b_to_a"],
        }

        features.append({
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": coordinates
            },
            "properties": properties
        })

        csv_rows.append(properties)

    geojson = {
        "type": "FeatureCollection",
        "name": "FloodSense_Koramangala_Road_Segments",
        "crs": {
            "type": "name",
            "properties": {
                "name": "urn:ogc:def:crs:OGC:1.3:CRS84"
            }
        },
        "features": features
    }

    geojson_path = OUTPUT / "roads.geojson"
    csv_path = OUTPUT / "road_segments.csv"

    with geojson_path.open("w", encoding="utf-8") as file:
        json.dump(geojson, file, ensure_ascii=False)

    fields = [
        "segment_id",
        "osm_way_id",
        "node_a",
        "node_b",
        "name",
        "highway",
        "length_m",
        "a_to_b",
        "b_to_a"
    ]

    with csv_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(csv_rows)

    print("ROAD EXPORT COMPLETED")
    print("Original directed edges:", len(graph["edges"]))
    print("Physical segments:", len(segments))
    print("GeoJSON features:", len(features))
    print("Unique OSM ways:", len({
        s["osm_way_id"] for s in segments.values()
    }))
    print("GeoJSON:", geojson_path)
    print("CSV:", csv_path)


if __name__ == "__main__":
    export_roads()
