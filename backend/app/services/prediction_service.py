
from datetime import datetime

from ..database.connection import connection


def _validate_prediction(prediction):
    road_id = prediction.get("road_id")
    segment_id = prediction.get("segment_id")
    risk_score = prediction.get("risk_score")
    forecast_at = prediction.get("forecast_at")
    source = prediction.get("source")

    if road_id is None and not segment_id:
        raise ValueError("Each prediction needs road_id or segment_id")

    if road_id is not None:
        if (
            isinstance(road_id, bool)
            or not isinstance(road_id, int)
            or road_id <= 0
        ):
            raise ValueError("road_id must be a positive integer")

    if isinstance(risk_score, bool) or not isinstance(risk_score, (int, float)):
        raise ValueError("risk_score must be numeric")

    if not 0 <= risk_score <= 1:
        raise ValueError("risk_score must be between 0 and 1")

    if segment_id is not None:
        if not isinstance(segment_id, str) or not segment_id.strip():
            raise ValueError("segment_id must be a non-empty string")

    if not isinstance(source, str) or not source.strip():
        raise ValueError("source must be a non-empty string")

    if not isinstance(forecast_at, str):
        raise ValueError("forecast_at must be an ISO 8601 timestamp")

    try:
        timestamp = datetime.fromisoformat(
            forecast_at.replace("Z", "+00:00")
        )
    except ValueError:
        raise ValueError("Invalid forecast_at timestamp")

    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("forecast_at must include a timezone")

    return (
        road_id,
        segment_id,
        float(risk_score),
        timestamp,
        source.strip()
    )


def save_predictions(predictions):
    if not isinstance(predictions, list) or not predictions:
        raise ValueError("predictions must be a non-empty list")

    validated = [
        _validate_prediction(item)
        for item in predictions
    ]

    saved = 0
    updated = 0

    with connection() as conn:
        with conn.cursor() as cur:
            for road_id, segment_id, risk_score, forecast_at, source in validated:

                if road_id is not None and segment_id is not None:
                    cur.execute(
                        """
                        SELECT id
                        FROM road_segments
                        WHERE id = %s AND segment_key = %s
                        """,
                        (road_id, segment_id)
                    )

                elif road_id is not None:
                    cur.execute(
                        """
                        SELECT id
                        FROM road_segments
                        WHERE id = %s
                        """,
                        (road_id,)
                    )

                else:
                    cur.execute(
                        """
                        SELECT id
                        FROM road_segments
                        WHERE segment_key = %s
                        """,
                        (segment_id,)
                    )

                road = cur.fetchone()

                if road is None:
                    raise ValueError(
                        f"Unknown or mismatched road reference: "
                        f"road_id={road_id}, segment_id={segment_id}"
                    )

                cur.execute(
                    """
                    INSERT INTO road_risk_observations
                        (road_segment_id, risk_score, forecast_at, source)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (road_segment_id, forecast_at, source)
                    DO UPDATE SET
                        risk_score = EXCLUDED.risk_score
                    RETURNING (xmax = 0) AS inserted
                    """,
                    (
                        road["id"],
                        risk_score,
                        forecast_at,
                        source
                    )
                )

                result = cur.fetchone()

                if result["inserted"]:
                    saved += 1
                else:
                    updated += 1

    return {
        "status": "success",
        "saved": saved,
        "updated": updated,
        "total_processed": saved + updated
    }
