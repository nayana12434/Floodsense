
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GRAPH_DIR = BACKEND_ROOT / "data" / "graphs"


class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "FloodSense"
    log_level: str = "INFO"

    pilot_lat: float = 12.9352
    pilot_lon: float = 77.6245
    pilot_radius_m: int = 2500

    database_url: str = ""
    prediction_api_key: str = ""
    cron_secret: str = ""

    weather_cache_seconds: int = 600
    graph_cache_dir: str = str(DEFAULT_GRAPH_DIR)

    routing_risk_weight: float = 8.0
    max_snap_distance_m: int = 150

    report_expiry_minutes: int = 120
    report_confirmation_threshold: int = 2
    report_confirmation_radius_m: int = 60

    cors_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def center(self):
        return (self.pilot_lat, self.pilot_lon)

    @property
    def cors_origin_list(self):
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


def validate_runtime_settings():
    """
    Validate deployment configuration.
    Development mode keeps its existing defaults.
    """
    if settings.app_env.strip().lower() != "production":
        return

    missing = []

    if not settings.database_url.strip():
        missing.append("DATABASE_URL")

    if not settings.prediction_api_key.strip():
        missing.append("PREDICTION_API_KEY")

    if not settings.cron_secret.strip():
        missing.append("CRON_SECRET")

    origins = settings.cors_origin_list

    if not origins:
        missing.append("CORS_ORIGINS")
    elif any(
        origin == "*"
        or "localhost" in origin.lower()
        or "127.0.0.1" in origin.lower()
        for origin in origins
    ):
        raise RuntimeError(
            "Production CORS_ORIGINS must contain actual frontend origins, "
            "not wildcard or localhost origins."
        )

    graph_file = Path(settings.graph_cache_dir) / "koramangala_drive.json"
    if not graph_file.is_file():
        missing.append("bundled road graph (data/graphs/koramangala_drive.json)")

    if missing:
        raise RuntimeError(
            "Missing required production environment variables: "
            + ", ".join(missing)
        )


@lru_cache
def get_settings():
    return Settings()


settings = get_settings()
