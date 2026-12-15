
import secrets

from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel

from ..config import settings
from ..services.prediction_service import save_predictions

router = APIRouter()


class RoadPrediction(BaseModel):
    road_id: int | None = None
    segment_id: str | None = None
    risk_score: float
    forecast_at: str
    source: str


class PredictionBatch(BaseModel):
    predictions: list[RoadPrediction]


@router.post("/predictions")
def upload_predictions(
    batch: PredictionBatch,
    prediction_key: str | None = Header(
        default=None,
        alias="X-Prediction-Key"
    )
):
    # Fail closed if the server has no configured API key.
    if not settings.prediction_api_key:
        raise HTTPException(
            status_code=503,
            detail="Prediction API authentication is not configured"
        )

    # Reject missing or incorrect keys.
    if (
        not prediction_key
        or not secrets.compare_digest(
            prediction_key,
            settings.prediction_api_key
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing prediction API key"
        )

    try:
        return save_predictions(
            [prediction.model_dump() for prediction in batch.predictions]
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to save road risk predictions"
        )
