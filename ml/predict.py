import pandas as pd
import numpy as np
from pathlib import Path

# ==========================================
# FLOODSENSE - FLOOD RISK PREDICTION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "ml" / "data" / "raw"
PREDICTION_DIR = PROJECT_ROOT / "ml" / "predictions"

RAIN_FILE = DATA_DIR / "rainfall.csv"
ROAD_FILE = DATA_DIR / "road_segments.csv"
MAPPING_FILE = DATA_DIR / "road_id_mapping.csv"
ELEVATION_FILE = DATA_DIR / "elevation.csv"

FLOOD_MAPPING_FILE = (
    DATA_DIR / "road_flood_mapping_filtered.csv"
)

OUTPUT_FILE = PREDICTION_DIR / "road_risk_predictions.csv"

MODEL_VERSION = "baseline-1.2"
PREDICTION_SOURCE = "rule_based_baseline"


# ==========================================
# LOAD DATA
# ==========================================

def load_data():

    print("\nLoading FloodSense datasets...")

    for file in [RAIN_FILE, ROAD_FILE, MAPPING_FILE]:

        if not file.exists():
            raise FileNotFoundError(f"Missing file: {file}")

    rainfall = pd.read_csv(RAIN_FILE)
    roads = pd.read_csv(ROAD_FILE)
    mapping = pd.read_csv(MAPPING_FILE)

    # Match official road IDs

    roads = roads.merge(
        mapping[["road_id", "segment_id"]],
        on="segment_id",
        how="inner",
        validate="one_to_one"
    )

    if roads["road_id"].duplicated().any():
        raise ValueError("Duplicate road IDs found.")

    # --------------------------------------
    # LOAD ELEVATION
    # --------------------------------------

    if ELEVATION_FILE.exists() and ELEVATION_FILE.stat().st_size > 0:

        elevation = pd.read_csv(ELEVATION_FILE)

        if {"road_id", "elevation_m"}.issubset(elevation.columns):

            elevation = elevation[
                ["road_id", "elevation_m"]
            ].drop_duplicates("road_id")

            roads = roads.merge(
                elevation,
                on="road_id",
                how="left",
                validate="one_to_one"
            )

        else:
            roads["elevation_m"] = np.nan

    else:
        roads["elevation_m"] = np.nan

    # --------------------------------------
    # LOAD FLOOD-LOCATION FEATURES
    # --------------------------------------

    print("\nLoading flood-location features...")

    if FLOOD_MAPPING_FILE.exists():

        flood_mapping = pd.read_csv(FLOOD_MAPPING_FILE)

        required_columns = [
            "segment_id",
            "source_file",
            "distance_m"
        ]

        for column in required_columns:

            if column not in flood_mapping.columns:
                raise ValueError(
                    f"Missing flood mapping column: {column}"
                )

        # Retain valid mappings within 500 metres.

        flood_mapping = flood_mapping[
            flood_mapping["distance_m"].between(0, 500)
        ].copy()

        flood_mapping["location_type"] = (
            flood_mapping["source_file"].map({
                "flood_prone_locations.kml.kml": "flood_prone",
                "low_lying_areas.kml.kml": "low_lying",
                "vulnerable_locations.kml.kml": "vulnerable"
            })
        )

        flood_mapping = flood_mapping.dropna(
            subset=["location_type"]
        )

        # Count locations for each road.

        flood_features = (
            flood_mapping
            .pivot_table(
                index="segment_id",
                columns="location_type",
                values="distance_m",
                aggfunc="count",
                fill_value=0
            )
            .reset_index()
        )

        # Ensure all columns exist.

        for column in [
            "flood_prone",
            "low_lying",
            "vulnerable"
        ]:

            if column not in flood_features.columns:
                flood_features[column] = 0

        flood_features = flood_features.rename(columns={
            "flood_prone": "flood_prone_count",
            "low_lying": "low_lying_count",
            "vulnerable": "vulnerable_count"
        })

        roads = roads.merge(
            flood_features,
            on="segment_id",
            how="left",
            validate="one_to_one"
        )

    else:

        print("Flood mapping file not found.")

        roads["flood_prone_count"] = 0
        roads["low_lying_count"] = 0
        roads["vulnerable_count"] = 0

    # Fill missing counts with zero.

    flood_columns = [
        "flood_prone_count",
        "low_lying_count",
        "vulnerable_count"
    ]

    roads[flood_columns] = (
        roads[flood_columns].fillna(0)
    )

    # --------------------------------------
    # PREPARE FLOOD SUSCEPTIBILITY SCORE
    # --------------------------------------

    roads["flood_location_count"] = (
        roads["flood_prone_count"]
        + roads["low_lying_count"]
        + roads["vulnerable_count"]
    )

    roads["near_flood_prone_location"] = (
        roads["flood_location_count"] > 0
    ).astype(int)

    # Initial heuristic susceptibility score.
    # These coefficients require future validation.

    roads["flood_location_risk"] = (
        0.50 * roads["flood_prone_count"].clip(upper=2) / 2
        + 0.30 * roads["low_lying_count"].clip(upper=2) / 2
        + 0.20 * roads["vulnerable_count"].clip(upper=2) / 2
    ).clip(0, 1)

    # --------------------------------------
    # PREPARE RAINFALL
    # --------------------------------------

    rainfall["precipitation_mm"] = pd.to_numeric(
        rainfall["precipitation_mm"],
        errors="coerce"
    ).fillna(0)

    if "rain_probability" not in rainfall.columns:
        rainfall["rain_probability"] = 0

    rainfall["rain_probability"] = pd.to_numeric(
        rainfall["rain_probability"],
        errors="coerce"
    ).fillna(0)

    if "time" not in rainfall.columns:
        raise ValueError("Missing rainfall timestamp column: time")

    print("\nDataset summary:")

    print("Rainfall records:", len(rainfall))
    print("Road segments:", len(roads))

    print(
        "Roads with elevation:",
        roads["elevation_m"].notna().sum()
    )

    print(
        "Roads without elevation:",
        roads["elevation_m"].isna().sum()
    )

    print(
        "Roads with nearby flood-related locations:",
        roads["near_flood_prone_location"].sum()
    )

    return rainfall, roads


# ==========================================
# ELEVATION VULNERABILITY
# ==========================================

def calculate_elevation_risk(roads):

    elevation = roads["elevation_m"]

    # Lower elevation receives higher relative
    # vulnerability within the available dataset.

    percentile = elevation.rank(pct=True)

    return (1 - percentile).clip(0, 1)


# ==========================================
# GENERATE PREDICTIONS
# ==========================================

def generate_predictions():

    rainfall, roads = load_data()

    roads["elevation_risk"] = (
        calculate_elevation_risk(roads)
    )

    print("\nGenerating road-wise predictions...")

    # Combine every road with every forecast timestamp.

    result = roads.merge(
        rainfall,
        how="cross"
    )

    result = result.rename(
        columns={"time": "forecast_at"}
    )

    # --------------------------------------
    # RAINFALL RISK
    # --------------------------------------

    result["rainfall_risk"] = (
        result["precipitation_mm"] / 20.0
    ).clip(0, 1)

    result["probability_risk"] = (
        result["rain_probability"] / 100.0
    ).clip(0, 1)

    result["rain_score"] = (
        0.70 * result["rainfall_risk"]
        + 0.30 * result["probability_risk"]
    )

    # --------------------------------------
    # COMBINE RISK COMPONENTS
    # --------------------------------------

    has_elevation = result["elevation_risk"].notna()

    # Weights:
    # Rainfall = 60%
    # Elevation = 25%
    # Flood-location susceptibility = 15%

    weighted_score = (
        0.60 * result["rain_score"]
        + 0.25 * result["elevation_risk"].fillna(0)
        + 0.15 * result["flood_location_risk"]
    )

    # If elevation is missing, redistribute its
    # weight across the available components.

    total_weight = (
        0.60
        + 0.15
        + 0.25 * has_elevation.astype(float)
    )

    result["risk_score"] = (
        weighted_score / total_weight
    )

    result["risk_score"] = (
        result["risk_score"]
        .clip(0, 1)
        .round(3)
    )

    # --------------------------------------
    # RISK CLASSIFICATION
    # --------------------------------------

    result["risk_level"] = np.select(
        [
            result["risk_score"] < 0.30,
            result["risk_score"] < 0.60,
            result["risk_score"] < 0.80
        ],
        [
            "LOW",
            "MODERATE",
            "HIGH"
        ],
        default="VERY HIGH"
    )

    # --------------------------------------
    # METADATA
    # --------------------------------------

    result["source"] = PREDICTION_SOURCE

    result["model_version"] = MODEL_VERSION

    # --------------------------------------
    # FINAL OUTPUT
    # --------------------------------------

    result = result[
        [
            "road_id",
            "segment_id",
            "osm_way_id",
            "risk_score",
            "risk_level",
            "forecast_at",
            "source",
            "model_version"
        ]
    ]

    # --------------------------------------
    # SAVE PREDICTIONS
    # --------------------------------------

    PREDICTION_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    result.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\n===================================")
    print("FLOODSENSE PREDICTIONS GENERATED")
    print("===================================")

    print("Total predictions:", len(result))

    print(
        "Unique roads:",
        result["road_id"].nunique()
    )

    print(
        "Forecast timestamps:",
        result["forecast_at"].nunique()
    )

    print("\nRisk distribution:")

    print(result["risk_level"].value_counts())

    print("\nRisk score summary:")

    print(result["risk_score"].describe())

    print("\nSample predictions:")

    print(result.head())

    print("\nSaved to:", OUTPUT_FILE)

    return result


# ==========================================
# BACKEND INTEGRATION FUNCTION
# ==========================================

def get_risk(road_id, time=None):

    if not OUTPUT_FILE.exists():

        raise FileNotFoundError(
            "Run generate_predictions() first."
        )

    data = pd.read_csv(OUTPUT_FILE)

    road_data = data[
        data["road_id"] == int(road_id)
    ]

    if road_data.empty:
        return None

    if time is not None:

        requested_time = pd.to_datetime(
            time,
            utc=True
        )

        forecast_times = pd.to_datetime(
            road_data["forecast_at"],
            utc=True
        )

        closest_index = (
            forecast_times - requested_time
        ).abs().idxmin()

        selected = road_data.loc[closest_index]

    else:

        selected = road_data.iloc[0]

    return {
        "road_id": int(selected["road_id"]),
        "risk_score": float(selected["risk_score"]),
        "risk_level": selected["risk_level"],
        "forecast_at": selected["forecast_at"],
        "source": selected["source"],
        "model_version": selected["model_version"]
    }


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":

    generate_predictions()