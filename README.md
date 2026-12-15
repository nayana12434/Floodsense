# FloodSense

Waterlogging-aware route comparison for Koramangala, Bengaluru.

## Architecture
- React + Leaflet frontend
- FastAPI backend; serves the built frontend in production
- OSMnx + NetworkX for driving-road graph and route computation
- Supabase PostgreSQL with PostGIS for persistent reports and geospatial records
- Open-Meteo hourly precipitation forecast

## Requirements
Python 3.11+, Node.js 20+, and a Supabase PostgreSQL project with PostGIS enabled.

## Local setup (Windows CMD)

1. Create backend environment:
   ```
   cd backend
   py -3.11 -m venv .venv
   .venv\Scripts\activate.bat
   python -m pip install -r requirements.txt
   copy .env.example .env
   ```
2. Edit `backend\.env` and set `DATABASE_URL` to your Supabase PostgreSQL connection string. Use the Supabase Connect panel and require SSL.
3. In Supabase SQL Editor, run `backend/sql/schema.sql`.
4. Start backend:
   ```
   python -m uvicorn app.main:app --reload
   ```
5. In a second CMD terminal:
   ```
   cd frontend
   npm install
   npm run dev
   ```
6. Open http://localhost:5173. API docs: http://127.0.0.1:8000/docs

## Tests
From `backend` with the virtual environment active:
```
python -m pytest -q
```

## Single-service deployment
Build the frontend (`cd frontend && npm install && npm run build`), then run the backend from `backend`. FastAPI serves `frontend/dist` when it exists. The included Dockerfile builds both frontend and backend into one container. Set `DATABASE_URL` as a deployment secret; never commit `.env`.

## API contract retained
- `GET /api/config` -> `{center, hotspots}`
- `GET /api/rain` -> `{rain_mm, forecast_time, source, period}`
- `GET /api/route?start_lat=...&start_lon=...&end_lat=...&end_lon=...&rain_mm=...` -> `{normal, safer}`
- `GET /api/reports`
- `POST /api/reports` with `{lat, lon, description?}`
- `POST /api/reports/{id}/confirm`

## Important limitations
The baseline risk adapter is rainfall-based and is not a validated flood probability. No real elevation-derived vulnerability or trained model is included yet; Person 2 should implement the documented `get_risk_for_road(road_id, lat, lon, at_time, rain_mm_h)` adapter with validated data. Citizen confirmation currently counts confirmations but does not authenticate distinct people; do not use it as authoritative closure evidence until authentication and per-user uniqueness are implemented. The app reports lower relative risk, never guaranteed safety.

## Current Implementation – Person 2

### Data Collection
- Rainfall forecast collected using Open-Meteo.
- Road network data collected from OpenStreetMap.
- Road IDs mapped using a consistent road_id and segment_id.
- Elevation data collected for 5,000 road segments so far.

### Data Preprocessing
- Combined road network, rainfall and elevation datasets.
- Generated road-level hourly features.
- Processed dataset contains 1,112,184 records and 15,447 unique roads.

### Features
- road_id
- segment_id
- osm_way_id
- highway
- length_m
- elevation_m
- forecast_at
- precipitation_mm
- rain_probability

### Prediction
- Rule-based baseline prediction implemented in predict.py.
- Supervised model training is pending reliable historical flood labels.
- flood_labels.csv is currently empty.

### Important Limitation
Elevation coverage is currently partial (5,000 of 15,447 roads). Missing elevation values must be handled carefully. Current risk scores are baseline estimates, not calibrated flood probabilities.