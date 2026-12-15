
import requests
import pandas as pd
from pathlib import Path

# ==========================================
# FLOODSENSE - RAINFALL DATA COLLECTION
# ==========================================

LATITUDE = 12.9352
LONGITUDE = 77.6245

URL = "https://api.open-meteo.com/v1/forecast"

PARAMS = {
    "latitude": LATITUDE,
    "longitude": LONGITUDE,
    "hourly": [
        "precipitation",
        "rain",
        "precipitation_probability"
    ],
    "past_days": 0,
    "forecast_days": 3,
    "timezone": "Asia/Kolkata"
}

# ==========================================
# FETCH DATA
# ==========================================

print("Connecting to Open-Meteo API...")

response = requests.get(URL, params=PARAMS, timeout=30)
response.raise_for_status()

data = response.json()

if "hourly" not in data:
    raise ValueError("Hourly rainfall data missing from API response.")

hourly = data["hourly"]

# ==========================================
# CREATE DATAFRAME
# ==========================================

rainfall_df = pd.DataFrame({
    "time": hourly["time"],
    "precipitation_mm": hourly["precipitation"],
    "rain_mm": hourly["rain"],
    "rain_probability": hourly["precipitation_probability"]
})

rainfall_df["latitude"] = LATITUDE
rainfall_df["longitude"] = LONGITUDE

# ==========================================
# VALIDATE DATA
# ==========================================

if rainfall_df.empty:
    raise ValueError("No rainfall records received.")

if rainfall_df["precipitation_mm"].isna().all():
    raise ValueError("All precipitation values are missing.")

print("\nRAINFALL DATA VALIDATION")

print("Total records:", len(rainfall_df))
print("Rainfall minimum:", rainfall_df["precipitation_mm"].min())
print("Rainfall maximum:", rainfall_df["precipitation_mm"].max())
print("Average rainfall:", rainfall_df["precipitation_mm"].mean())
print("Hours with rainfall:", (rainfall_df["precipitation_mm"] > 0).sum())
print("Hours with rain probability:", (rainfall_df["rain_probability"] > 0).sum())

# ==========================================
# SAVE CSV
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_PATH = (
    PROJECT_ROOT / "ml" / "data" / "raw" / "rainfall.csv"
)

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

rainfall_df.to_csv(OUTPUT_PATH, index=False)

print("\nRAINFALL COLLECTION SUCCESSFUL!")
print("Saved file:", OUTPUT_PATH)

print("\nFirst 10 records:")
print(rainfall_df.head(10))
