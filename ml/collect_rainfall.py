import requests
import pandas as pd
from pathlib import Path

# --------------------------------
# FLOODSENSE RAINFALL COLLECTION
# --------------------------------

# Pilot area: Koramangala, Bengaluru

LATITUDE = 12.9352
LONGITUDE = 77.6245

# Open-Meteo API
URL = "https://api.open-meteo.com/v1/forecast"

params = {
    "latitude": LATITUDE,
    "longitude": LONGITUDE,
    "hourly": [
        "precipitation",
        "rain",
        "precipitation_probability"
    ],
    "past_days": 1,
    "forecast_days": 2,
    "timezone": "Asia/Kolkata"
}

# --------------------------------
# FETCH DATA
# --------------------------------

print("Connecting to Open-Meteo API...")

response = requests.get(
    URL,
    params=params,
    timeout=30
)

response.raise_for_status()

data = response.json()

# --------------------------------
# CONVERT INTO DATAFRAME
# --------------------------------

hourly = data["hourly"]

rainfall_df = pd.DataFrame({
    "time": hourly["time"],
    "precipitation_mm": hourly["precipitation"],
    "rain_mm": hourly["rain"],
    "rain_probability": hourly[
        "precipitation_probability"
    ]
})

# Add location information

rainfall_df["latitude"] = LATITUDE
rainfall_df["longitude"] = LONGITUDE

# --------------------------------
# SAVE CSV
# --------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_PATH = (
    PROJECT_ROOT /
    "ml" /
    "data" /
    "raw" /
    "rainfall.csv"
)

OUTPUT_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)

rainfall_df.to_csv(
    OUTPUT_PATH,
    index=False
)

# --------------------------------
# DISPLAY RESULTS
# --------------------------------

print("\nRAINFALL DATA COLLECTION SUCCESSFUL!")

print("\nFirst 10 Records:")

print(rainfall_df.head(10))

print("\nTotal Records:", len(rainfall_df))

print("\nSaved File:", OUTPUT_PATH)