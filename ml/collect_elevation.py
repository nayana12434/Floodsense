import requests
import pandas as pd
import time
import json

from pathlib import Path
from shapely.geometry import shape

# ==========================================
# FLOODSENSE - ELEVATION COLLECTION
# ==========================================

print("\nFLOODSENSE ELEVATION COLLECTION")
print("=" * 55)

# ==========================================
# FILE PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "ml" / "data" / "raw"

GEOJSON_PATH = DATA_DIR / "roads.geojson"
MAPPING_PATH = DATA_DIR / "road_id_mapping.csv"
OUTPUT_PATH = DATA_DIR / "elevation.csv"

# ==========================================
# API CONFIGURATION
# ==========================================

API_URL = "https://api.open-meteo.com/v1/elevation"

BATCH_SIZE = 100
MAX_RETRIES = 3

# ==========================================
# CHECK INPUT FILES
# ==========================================

for file_path in [GEOJSON_PATH, MAPPING_PATH]:

    if not file_path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    if file_path.stat().st_size == 0:
        raise ValueError(
            f"File is empty: {file_path}"
        )

# ==========================================
# LOAD ROAD DATA
# ==========================================

print("\nLoading road network...")

with open(GEOJSON_PATH, "r", encoding="utf-8") as file:
    geojson_data = json.load(file)

mapping = pd.read_csv(MAPPING_PATH)

if geojson_data.get("type") != "FeatureCollection":
    raise ValueError("Invalid GeoJSON FeatureCollection.")

required_columns = [
    "road_id",
    "segment_id",
    "osm_way_id"
]

for column in required_columns:

    if column not in mapping.columns:
        raise ValueError(
            f"Missing mapping column: {column}"
        )

if mapping["segment_id"].duplicated().any():
    raise ValueError("Duplicate segment IDs in mapping.")

if mapping["road_id"].duplicated().any():
    raise ValueError("Duplicate road IDs in mapping.")

# ==========================================
# EXTRACT ROAD GEOMETRIES
# ==========================================

road_records = []

for feature in geojson_data["features"]:

    properties = feature["properties"]

    if "segment_id" not in properties:
        raise ValueError("GeoJSON feature missing segment_id.")

    geometry = shape(feature["geometry"])

    if geometry.geom_type != "LineString":
        raise ValueError(
            f"Unexpected geometry: {geometry.geom_type}"
        )

    midpoint = geometry.interpolate(
        0.5,
        normalized=True
    )

    road_records.append({

        "segment_id": properties["segment_id"],

        "latitude": midpoint.y,

        "longitude": midpoint.x

    })

roads = pd.DataFrame(road_records)

print("GeoJSON road segments:", len(roads))
print("Road mappings:", len(mapping))

# ==========================================
# MATCH ROAD IDENTIFIERS
# ==========================================

roads = roads.merge(
    mapping[
        ["road_id", "segment_id", "osm_way_id"]
    ],
    on="segment_id",
    how="left",
    validate="one_to_one"
)

if roads["road_id"].isna().any():
    raise ValueError("Some roads have no road_id mapping.")

if roads["road_id"].nunique() != len(roads):
    raise ValueError("Duplicate road IDs found.")

if len(roads) != len(mapping):
    raise ValueError("Road and mapping counts do not match.")

# ==========================================
# VALIDATE COORDINATES
# ==========================================

if roads[["latitude", "longitude"]].isna().any().any():
    raise ValueError("Missing road coordinates.")

if not roads["latitude"].between(-90, 90).all():
    raise ValueError("Invalid latitude values.")

if not roads["longitude"].between(-180, 180).all():
    raise ValueError("Invalid longitude values.")

print("\nRoad IDs matched successfully.")
print("Midpoints calculated successfully.")

# ==========================================
# ==========================================
# RESUME EXISTING ELEVATION COLLECTION
# ==========================================

if OUTPUT_PATH.exists() and OUTPUT_PATH.stat().st_size > 0:

    existing_df = pd.read_csv(OUTPUT_PATH)

    completed_ids = set(
        existing_df["road_id"].astype(int)
    )

    print(
        f"\nAlready collected: {len(completed_ids)} roads"
    )

else:

    existing_df = pd.DataFrame()

    completed_ids = set()

# Only process roads without elevation data
roads = roads[
    ~roads["road_id"].astype(int).isin(completed_ids)
].copy()

total_remaining = len(roads)

print("Remaining roads:", total_remaining)

# ==========================================
# COLLECT REMAINING ELEVATION
# ==========================================

results_count = 0

for start in range(0, total_remaining, BATCH_SIZE):

    batch = roads.iloc[start:start + BATCH_SIZE]

    params = {
        "latitude": ",".join(
            batch["latitude"].map(str)
        ),
        "longitude": ",".join(
            batch["longitude"].map(str)
        )
    }

    success = False

    for attempt in range(5):

        try:

            response = requests.get(
                API_URL,
                params=params,
                timeout=60
            )

            if response.status_code == 429:

                wait_time = 60 * (attempt + 1)

                print(
                    f"API rate limit reached. "
                    f"Waiting {wait_time} seconds..."
                )

                time.sleep(wait_time)

                continue

            response.raise_for_status()

            elevations = response.json()["elevation"]

            if len(elevations) != len(batch):
                raise ValueError(
                    "Elevation response count mismatch"
                )

            if any(value is None for value in elevations):
                raise ValueError("Missing elevation values")

            batch_results = pd.DataFrame({

                "road_id": batch["road_id"].astype(int).values,

                "segment_id": batch["segment_id"].values,

                "osm_way_id": batch["osm_way_id"].astype(int).values,

                "latitude": batch["latitude"].values,

                "longitude": batch["longitude"].values,

                "elevation_m": elevations,

                "source": "Open-Meteo Copernicus GLO-90"

            })

            batch_results.to_csv(
                OUTPUT_PATH,
                mode="a",
                header=not OUTPUT_PATH.exists()
                    or OUTPUT_PATH.stat().st_size == 0,
                index=False
            )

            results_count += len(batch_results)

            success = True

            break

        except requests.RequestException as error:

            print("API error:", error)

            time.sleep(15)

    if not success:

        raise RuntimeError(
            f"Collection stopped at batch {start}. "
            "Run the script again to resume."
        )

    print(
        f"Newly collected: "
        f"{results_count}/{total_remaining}"
    )

    time.sleep(5)

print("\nElevation collection finished.")
# ==========================================

if OUTPUT_PATH.exists():
    OUTPUT_PATH.unlink()

total = len(roads)

# ==========================================
# COLLECT ELEVATION
# ==========================================

print("\nStarting Open-Meteo API requests...")

results_count = 0

for start in range(0, total, BATCH_SIZE):

    batch = roads.iloc[
        start:start + BATCH_SIZE
    ]

    params = {

        "latitude": ",".join(
            batch["latitude"].map(str)
        ),

        "longitude": ",".join(
            batch["longitude"].map(str)
        )

    }

    success = False

    for attempt in range(MAX_RETRIES):

        try:

            response = requests.get(
                API_URL,
                params=params,
                timeout=60
            )

            response.raise_for_status()

            data = response.json()

            if "elevation" not in data:
                raise ValueError(
                    f"Invalid API response: {data}"
                )

            elevations = data["elevation"]

            if len(elevations) != len(batch):
                raise ValueError(
                    "Elevation response count mismatch."
                )

            if any(value is None for value in elevations):
                raise ValueError(
                    "Missing elevation values."
                )

            batch_results = pd.DataFrame({

                "road_id": batch["road_id"].astype(int).values,

                "segment_id": batch["segment_id"].values,

                "osm_way_id": batch["osm_way_id"].astype(int).values,

                "latitude": batch["latitude"].values,

                "longitude": batch["longitude"].values,

                "elevation_m": elevations,

                "source": "Open-Meteo Copernicus GLO-90"

            })

            batch_results.to_csv(
                OUTPUT_PATH,
                mode="a",
                header=not OUTPUT_PATH.exists(),
                index=False
            )

            results_count += len(batch_results)

            success = True

            break

        except Exception as error:

            print(
                f"Batch {start} failed "
                f"(attempt {attempt + 1}): {error}"
            )

            time.sleep(3)

    if not success:

        raise RuntimeError(
            f"Batch failed permanently at row {start}. "
            f"Partial results are saved in {OUTPUT_PATH}"
        )

    print(
        f"Processed {results_count}/{total} road segments"
    )

    time.sleep(0.2)

# ==========================================
# FINAL VALIDATION
# ==========================================

elevation_df = pd.read_csv(OUTPUT_PATH)

if len(elevation_df) != total:
    raise ValueError("Incorrect elevation record count.")

if elevation_df["road_id"].nunique() != total:
    raise ValueError("Duplicate road IDs found.")

if elevation_df["elevation_m"].isna().any():
    raise ValueError("Missing elevation values.")

# ==========================================
# FINAL REPORT
# ==========================================

print("\n" + "=" * 55)

print("ELEVATION COLLECTION SUCCESSFUL!")

print("\nTotal road segments:", len(elevation_df))

print(
    "Average elevation:",
    round(elevation_df["elevation_m"].mean(), 2),
    "metres"
)

print(
    "Minimum elevation:",
    round(elevation_df["elevation_m"].min(), 2),
    "metres"
)

print(
    "Maximum elevation:",
    round(elevation_df["elevation_m"].max(), 2),
    "metres"
)

print("\nFirst 5 records:")

print(elevation_df.head())

print("\nSaved file:")

print(OUTPUT_PATH)

print("\nFLOODSENSE ELEVATION COLLECTION COMPLETED!")