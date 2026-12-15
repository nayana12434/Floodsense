from pydantic import BaseModel, Field, ConfigDict

class Point(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)

class ReportCreate(Point):
    description: str | None = Field(default=None, max_length=500)

class RouteResponse(BaseModel):
    normal: dict
    safer: dict | None
