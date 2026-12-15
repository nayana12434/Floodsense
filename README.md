# FloodSense
Waterlogging-aware routing (prototype). Orange = shortest route, green = lower risk.
Needs Python 3.11+, Node 20+ and internet.

## Run (Windows PowerShell)
Terminal 1:

    cd backend
    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m uvicorn app.main:app --reload

Terminal 2:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. Tests: in `backend`, run `.venv\Scripts\python -m pytest`.

## Team
- Person 1: `backend/app/main.py`, `routing.py`, deployment, GitHub
- Person 2: `ml/`, `backend/app/risk.py`, `backend/data/`
- Person 3: `frontend/`, `reports.py`

## Limits
Hotspots are made-up samples. Reports have no login or spam protection.
Storm replay, photo upload, PostGIS and LightGBM are not built yet.
