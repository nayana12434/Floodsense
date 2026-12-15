import pandas as pd
from pathlib import Path

# ==========================================
# FLOODSENSE - DATA PREPROCESSING
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = PROJECT_ROOT / "ml" / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "ml" / "data" / "processed"

RAIN_FILE = RAW_DIR / "rainfall.csv"
ROAD_FILE = RAW_DIR / "road_segments.csv"
MAPPING_FILE = RAW_DIR / "road_id_mapping.csv"
ELEVATION_FILE = RAW_DIR / "elevation.csv"

OUTPUT_FILE = PROCESSED_DIR / "road_features.csv"


def preprocess_data():

    print("\nFLOODSENSE DATA PREPROCESSING")
    print("=" * 45)

    # Create processed directory
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # --------------------------------------
    # 1. Load datasets
    # --------------------------------------

    print("\nLoading datasets...")

    rainfall = pd.read_csv(RAIN_FILE)
    roads = pd.read_csv(ROAD_FILE)
    mapping = pd.read_csv(MAPPING_FILE)

    print("Rainfall records:", len(rainfall))
    print("Road segments:", len(roads))
    print("Road mappings:", len(mapping))

    # --------------------------------------
    # 2. Validate required columns
    # --------------------------------------

    required_road_columns = [
        "segment_id",
        "osm_way_id",
        "highway",
        "length_m"
    ]

    required_mapping_columns = [
        "road_id",
        "segment_id"
    ]

    required_rain_columns = [
        "time",
        "precipitation_mm"
    ]

    for column in required_road_columns:
        if column not in roads.columns:
            raise ValueError(f"Missing road column: {column}")

    for column in required_mapping_columns:
        if column not in mapping.columns:
            raise ValueError(f"Missing mapping column: {column}")

    for column in required_rain_columns:
        if column not in rainfall.columns:
            raise ValueError(f"Missing rainfall column: {column}")

    # --------------------------------------
    # 3. Match official road IDs
    # --------------------------------------

    print("\nMatching road IDs...")

    if mapping["segment_id"].duplicated().any():
        raise ValueError("Duplicate segment IDs in mapping file.")

    roads = roads.merge(
        mapping[["road_id", "segment_id"]],
        on="segment_id",
        how="inner",
        validate="one_to_one"
    )

    if roads["road_id"].duplicated().any():
        raise ValueError("Duplicate road IDs found.")

    print("Matched roads:", len(roads))

    # --------------------------------------
    # 4. Load elevation data
    # --------------------------------------

    print("\nLoading elevation data...")

    if ELEVATION_FILE.exists() and ELEVATION_FILE.stat().st_size > 0:

        elevation = pd.read_csv(ELEVATION_FILE)

        required_elevation_columns = [
            "road_id",
            "elevation_m"
        ]

        for column in required_elevation_columns:
            if column not in elevation.columns:
                raise ValueError(
                    f"Missing elevation column: {column}"
                )

        elevation = elevation[
            ["road_id", "elevation_m"]
        ].drop_duplicates("road_id")

        roads = roads.merge(
            elevation,
            on="road_id",
            how="left",
            validate="one_to_one"
        )

        print(
            "Elevation records matched:",
            roads["elevation_m"].notna().sum()
        )

    else:

        roads["elevation_m"] = pd.NA

        print("Elevation dataset not available.")

    # --------------------------------------
    # 5. Prepare rainfall data
    # --------------------------------------

    print("\nPreparing rainfall features...")

    if "rain_probability" not in rainfall.columns:
        rainfall["rain_probability"] = 0

    rainfall["rain_probability"] = (
        rainfall["rain_probability"].fillna(0)
    )

    rainfall["precipitation_mm"] = (
        rainfall["precipitation_mm"].fillna(0)
    )

    rainfall = rainfall.rename(
        columns={"time": "forecast_at"}
    )

    rainfall = rainfall[
        [
            "forecast_at",
            "precipitation_mm",
            "rain_probability"
        ]
    ]

    # --------------------------------------
    # 6. Combine roads and rainfall
    # --------------------------------------

    print("\nCombining road and rainfall data...")

    roads["join_key"] = 1
    rainfall["join_key"] = 1

    processed = roads.merge(
        rainfall,
        on="join_key"
    )

    processed = processed.drop(columns=["join_key"])

    # --------------------------------------
    # 7. Select final features
    # --------------------------------------

    final_columns = [
        "road_id",
        "segment_id",
        "osm_way_id",
        "highway",
        "length_m",
        "elevation_m",
        "forecast_at",
        "precipitation_mm",
        "rain_probability"
    ]

    processed = processed[final_columns]

    # --------------------------------------
    # 8. Validate processed dataset
    # --------------------------------------

    print("\nValidating processed dataset...")

    if processed.empty:
        raise ValueError("Processed dataset is empty.")

    if processed["road_id"].isna().any():
        raise ValueError("Missing road IDs found.")

    if processed["forecast_at"].isna().any():
        raise ValueError("Missing forecast timestamps found.")

    # --------------------------------------
    # 9. Save processed dataset
    # --------------------------------------

    processed.to_csv(OUTPUT_FILE, index=False)

    print("\n" + "=" * 45)
    print("PREPROCESSING COMPLETED")
    print("=" * 45)

    print("Total processed records:", len(processed))
    print("Unique roads:", processed["road_id"].nunique())
    print(
        "Missing elevation values:",
        processed["elevation_m"].isna().sum()
    )

    print("\nSaved file:", OUTPUT_FILE)


if __name__ == "__main__":
    preprocess_data()