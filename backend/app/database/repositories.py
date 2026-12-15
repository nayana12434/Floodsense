
from .connection import connection
from ..config import settings


def create_report(lat, lon, description=None):
    with connection() as conn:
        row = conn.execute(
            """
            INSERT INTO flood_reports
                (location, description, confirmations, expires_at)
            VALUES (
                ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                %s, 1, now() + (%s * interval '1 minute')
            )
            RETURNING id,
                ST_Y(location::geometry) AS lat,
                ST_X(location::geometry) AS lon,
                confirmations, expires_at
            """,
            (lon, lat, description, settings.report_expiry_minutes)
        ).fetchone()
        return dict(row)


def list_active_reports():
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT id,
                ST_Y(location::geometry) AS lat,
                ST_X(location::geometry) AS lon,
                confirmations, description, expires_at
            FROM flood_reports
            WHERE expires_at > now()
            ORDER BY created_at DESC
            """
        ).fetchall()
        return [dict(row) for row in rows]


def confirm_report(report_id):
    with connection() as conn:
        row = conn.execute(
            """
            UPDATE flood_reports
            SET confirmations = confirmations + 1,
                expires_at = GREATEST(
                    expires_at,
                    now() + (%s * interval '1 minute')
                )
            WHERE id = %s AND expires_at > now()
            RETURNING id
            """,
            (settings.report_expiry_minutes, report_id)
        ).fetchone()
        return row is not None


def list_active_road_risks():
    """
    Return every road segment, including segments without predictions.
    Dictionary is keyed by numeric Supabase road_id.
    """
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT
                rs.id AS road_id,
                rs.segment_key,
                forecast.risk_score,
                forecast.forecast_at,
                forecast.source
            FROM road_segments rs
            LEFT JOIN LATERAL (
                SELECT
                    rro.risk_score,
                    rro.forecast_at,
                    rro.source
                FROM road_risk_observations rro
                WHERE rro.road_segment_id = rs.id
                  AND rro.forecast_at >= now()
                  AND rro.risk_score BETWEEN 0 AND 1
                ORDER BY
                    rro.forecast_at ASC,
                    rro.created_at DESC
                LIMIT 1
            ) forecast ON TRUE
            WHERE rs.segment_key IS NOT NULL
            ORDER BY rs.id
            """
        ).fetchall()

        return {
            row["road_id"]: {
                "segment_key": row["segment_key"],
                "risk_score": (
                    float(row["risk_score"])
                    if row["risk_score"] is not None
                    else None
                ),
                "forecast_at": row["forecast_at"],
                "source": row["source"]
            }
            for row in rows
        }


def cleanup_expired_reports():
    """
    Permanently delete expired citizen reports.
    Historical road-risk observations are not affected.
    """
    with connection() as conn:
        result = conn.execute(
            """
            DELETE FROM flood_reports
            WHERE expires_at <= now()
            """
        )
        return result.rowcount
