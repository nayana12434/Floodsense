from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "FloodSense"
    log_level: str = "INFO"
    pilot_lat: float = 12.9352
    pilot_lon: float = 77.6245
    pilot_radius_m: int = 2500
    database_url: str = ""
    weather_cache_seconds: int = 600
    graph_cache_dir: str = "./data/graphs"
    routing_risk_weight: float = 8.0
    report_expiry_minutes: int = 120
    report_confirmation_threshold: int = 2
    report_confirmation_radius_m: int = 60
    cors_origins: str = "http://localhost:5173"
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def center(self):
        return (self.pilot_lat, self.pilot_lon)

    @property
    def cors_origin_list(self):
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

@lru_cache
def get_settings():
    return Settings()

settings = get_settings()
