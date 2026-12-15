from pathlib import Path
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from .config import settings
from .api import health, routes, weather, reports
from .database.connection import close_pool

app = FastAPI(title=settings.app_name, version="1.0.0",
              description="Waterlogging-aware routing for Koramangala, Bengaluru.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list,
                   allow_credentials=False, allow_methods=["GET","POST"],
                   allow_headers=["Content-Type"])
app.include_router(health.router, prefix="/api")
app.include_router(routes.router, prefix="/api")
app.include_router(weather.router, prefix="/api")
app.include_router(reports.router, prefix="/api")

@app.on_event("shutdown")
def shutdown():
    close_pool()

frontend_dist = Path(os.getenv("FRONTEND_DIST", str(Path(__file__).resolve().parents[2] / "frontend" / "dist")))
if frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=frontend_dist / "assets"), name="assets")
    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str):
        candidate = frontend_dist / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(frontend_dist / "index.html")
