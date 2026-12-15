
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timezone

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

OUTPUT_FILE = PREDICTION_DIR / "road_risk_predictions.csv"

MODEL_VERSION = "baseline-1.0"
PREDICTION_SOURCE = "rule_based_baseline"


# ==========================================
# LOAD DATA
# ==========================================

def load_data():

    print("\nLoading FloodSense datasets...")

    required_files = [RAIN_FILE, ROAD_FILE, MAPPING_FILE]

    for file in required_files:
        if not file.exists():
            raise FileNotFoundError(f"Missing required file: {file}")

    rainfall = pd.read_csv(RAIN_FILE)
    roads = pd.read_csv(ROAD_FILE)
    mapping = pd.read_csv(MAPPING_FILE)

    # Check required columns
    if "time" not in rainfall.columns:
        raise ValueError("Rainfall data must contain a time column.")

    if "precipitation_mm" not in rainfall.columns:
        raise ValueError("Rainfall data must contain precipitation_mm.")

    # Match official road IDs
    roads = roads.merge(
        mapping[["road_id", "segment_id"]],
        on="segment_id",
        how="inner"
    )

    # Load elevation if available
    if ELEVATION_FILE.exists() and ELEVATION_FILE.stat().st_size > 0:

        elevation = pd.read_csv(ELEVATION_FILE)

        if {"road_id", "elevation_m"}.issubset(elevation.columns):

            elevation = elevation[
                ["road_id", "elevation_m"]
            ].drop_duplicates("road_id")

            roads = roads.merge(
                elevation,
                on="road_id",
                how="left"
            )

            print("Elevation data loaded.")

        else:
            roads["elevation_m"] = np.nan

    else:
        roads["elevation_m"] = np.nan
        print("Elevation data not available. Using rainfall-only baseline.")

    print("Rainfall records:", len(rainfall))
    print("Road segments:", len(roads))

    return rainfall, roads


# ==========================================
# CALCULATE ELEVATION VULNERABILITY
# ==========================================

def calculate_elevation_risk(roads):

    elevation = roads["elevation_m"]

    if elevation.notna().sum() < 2:
        return pd.Series(0.5, index=roads.index)

    # Lower elevation receives a higher relative vulnerability score.
    percentile = elevation.rank(pct=True)

    elevation_risk = 1 - percentile

    # Missing elevation receives a neutral score.
    elevation_risk = elevation_risk.fillna(0.5)

    return elevation_risk.clip(0, 1)


# ==========================================
# CALCULATE FLOOD RISK
# ==========================================

def calculate_risk(rainfall_mm, rain_probability, elevation_risk):

    # Normalize rainfall intensity.
    rainfall_risk = min(max(float(rainfall_mm) / 20.0, 0), 1)

    # Normalize rain probability.
    probability_risk = min(
        max(float(rain_probability) / 100.0, 0),
        1
    )

    # Rainfall contribution.
    rain_score = (
        0.70 * rainfall_risk +
        0.30 * probability_risk
    )

    # When elevation is available, combine both factors.
    # Otherwise, use rainfall only.
    risk_score = (
        0.70 * rain_score +
        0.30 * elevation_risk
    )

    return round(float(np.clip(risk_score, 0, 1)), 3)


# ==========================================
# RISK LEVEL
# ==========================================

def get_risk_level(score):

    if score < 0.30:
        return "LOW"

    elif score < 0.60:
        return "MODERATE"

    elif score < 0.80:
        return "HIGH"

    else:
        return "VERY HIGH"


# ==========================================
# GENERATE ROAD-WISE PREDICTIONS
# ==========================================

def generate_predictions():

    rainfall, roads = load_data()

    roads["elevation_risk"] = calculate_elevation_risk(roads)

    # Use neutral elevation vulnerability when no elevation exists.
    elevation_available = roads["elevation_m"].notna().sum() >= 2

    if not elevation_available:
        roads["elevation_risk"] = 0

    predictions = []

    print("\nGenerating road-wise flood risk predictions...")

    for _, rain in rainfall.iterrows():

        forecast_time = str(rain["time"])

        rainfall_mm = rain["precipitation_mm"]

        rain_probability = rain.get("rain_probability", 0)

        if pd.isna(rainfall_mm):
            rainfall_mm = 0

        if pd.isna(rain_probability):
            rain_probability = 0

        for _, road in roads.iterrows():

            elevation_risk = road["elevation_risk"]

            score = calculate_risk(
                rainfall_mm,
                rain_probability,
                elevation_risk
            )

            predictions.append({

                "road_id": int(road["road_id"]),

                "segment_id": road["segment_id"],

                "osm_way_id": road["osm_way_id"],

                "risk_score": score,

                "risk_level": get_risk_level(score),

                "forecast_at": forecast_time,

                "source": PREDICTION_SOURCE,

                "model_version": MODEL_VERSION

            })

    result = pd.DataFrame(predictions)

    PREDICTION_DIR.mkdir(parents=True, exist_ok=True)

    result.to_csv(OUTPUT_FILE, index=False)

    print("\n===================================")
    print("FLOODSENSE PREDICTIONS GENERATED")
    print("===================================")

    print("Total predictions:", len(result))
    print("Unique roads:", result["road_id"].nunique())
    print("Forecast timestamps:", result["forecast_at"].nunique())

    print("\nRisk distribution:")
    print(result["risk_level"].value_counts())

    print("\nSaved to:", OUTPUT_FILE)

    return result


# ==========================================
# BACKEND INTEGRATION FUNCTION
# ==========================================

def get_risk(road_id, time=None):

    if not OUTPUT_FILE.exists():
        raise FileNotFoundError(
            "Predictions not found. Run generate_predictions() first."
        )

    data = pd.read_csv(OUTPUT_FILE)

    road_data = data[data["road_id"] == int(road_id)]

    if road_data.empty:
        return None

    if time is not None:

        requested_time = pd.to_datetime(time, utc=True)

        forecast_times = pd.to_datetime(
            road_data["forecast_at"],
            utc=True
        )

        closest_index = (
            (forecast_times - requested_time).abs()
        ).idxmin()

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
