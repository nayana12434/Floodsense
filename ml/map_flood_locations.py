import json
import pandas as pd

from pathlib import Path
from shapely.geometry import shape, Point
from shapely.ops import transform as shapely_transform
from pyproj import Transformer


# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

RAW_DIR = BASE_DIR / "data" / "raw"

ROADS_FILE = RAW_DIR / "roads.geojson"

FLOOD_DIR = RAW_DIR / "flood_locations"

OUTPUT_FILE = RAW_DIR / "road_flood_mapping.csv"


# --------------------------------------------------
# COORDINATE CONVERSION
# Bengaluru: WGS84 -> UTM Zone 43N
# This allows distance calculations in metres.
# --------------------------------------------------

transformer = Transformer.from_crs(
    "EPSG:4326",
    "EPSG:32643",
    always_xy=True
)


def project_geometry(geometry):
    return shapely_transform(
        transformer.transform,
        geometry
    )


# --------------------------------------------------
# LOAD ROAD NETWORK
# --------------------------------------------------

print("Loading road network...")

with open(ROADS_FILE, "r", encoding="utf-8") as file:
    road_data = json.load(file)

roads = []

for feature in road_data["features"]:

    properties = feature["properties"]

    geometry = shape(feature["geometry"])

    projected_geometry = project_geometry(geometry)

    roads.append({
        "segment_id": properties["segment_id"],
        "osm_way_id": properties["osm_way_id"],
        "name": properties.get("name"),
        "geometry": projected_geometry
    })

print("Total roads loaded:", len(roads))


# --------------------------------------------------
# LOAD FLOOD-RELATED KML FILES
# --------------------------------------------------

print("\nLoading flood-related locations...")

import xml.etree.ElementTree as ET

flood_locations = []

kml_files = list(FLOOD_DIR.glob("*.kml"))

for kml_file in kml_files:

    print("Reading:", kml_file.name)

    tree = ET.parse(kml_file)
    root = tree.getroot()

    for placemark in root.iter():

        if not placemark.tag.endswith("Placemark"):
            continue

        name_element = next(
            (e for e in placemark if e.tag.endswith("name")),
            None
        )

        point_element = next(
            (e for e in placemark.iter()
             if e.tag.endswith("Point")),
            None
        )

        if point_element is None:
            continue

        coordinates_element = next(
            (e for e in point_element.iter()
             if e.tag.endswith("coordinates")),
            None
        )

        if coordinates_element is None:
            continue

        coordinates = coordinates_element.text.strip().split(",")

        longitude = float(coordinates[0])
        latitude = float(coordinates[1])

        flood_locations.append({
            "location_name": (
                name_element.text.strip()
                if name_element is not None and name_element.text
                else "Unnamed"
            ),
            "source_file": kml_file.name,
            "longitude": longitude,
            "latitude": latitude
        })


print("Total flood-related locations:", len(flood_locations))


# --------------------------------------------------
# MAP EACH LOCATION TO THE NEAREST ROAD
# --------------------------------------------------

print("\nMapping locations to nearest roads...")

results = []

for index, location in enumerate(flood_locations):

    point = Point(
        location["longitude"],
        location["latitude"]
    )

    projected_point = project_geometry(point)

    nearest_road = min(
        roads,
        key=lambda road: road["geometry"].distance(projected_point)
    )

    distance_m = nearest_road["geometry"].distance(projected_point)

    results.append({
        "location_name": location["location_name"],
        "source_file": location["source_file"],
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "segment_id": nearest_road["segment_id"],
        "osm_way_id": nearest_road["osm_way_id"],
        "road_name": nearest_road["name"],
        "distance_m": round(distance_m, 2)
    })

    if (index + 1) % 50 == 0:
        print(f"Processed {index + 1} locations")


# --------------------------------------------------
# SAVE RESULTS
# --------------------------------------------------

df = pd.DataFrame(results)

df.to_csv(OUTPUT_FILE, index=False)

print("\nMapping completed successfully!")

print("Locations mapped:", len(df))

print("Output saved to:", OUTPUT_FILE)

print("\nSample results:")
print(df.head())

print("\nDistance summary:")
print(df["distance_m"].describe())