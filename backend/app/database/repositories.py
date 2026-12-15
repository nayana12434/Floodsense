from .connection import connection
from ..config import settings

def create_report(lat, lon, description=None):
    with connection() as conn:
        row = conn.execute(
            """INSERT INTO flood_reports (location, description, confirmations, expires_at)
               VALUES (ST_SetSRID(ST_MakePoint(%s,%s),4326)::geography, %s, 1,
                       now() + (%s * interval '1 minute'))
               RETURNING id, ST_Y(location::geometry) AS lat, ST_X(location::geometry) AS lon,
                         confirmations, expires_at""",
            (lon, lat, description, settings.report_expiry_minutes)).fetchone()
        return dict(row)

def list_active_reports():
    with connection() as conn:
        rows = conn.execute(
            """SELECT id, ST_Y(location::geometry) AS lat, ST_X(location::geometry) AS lon,
                      confirmations, description, expires_at
               FROM flood_reports WHERE expires_at > now() ORDER BY created_at DESC""").fetchall()
        return [dict(r) for r in rows]

def confirm_report(report_id):
    with connection() as conn:
        row = conn.execute(
            """UPDATE flood_reports SET confirmations = confirmations + 1,
                      expires_at = GREATEST(expires_at, now() + (%s * interval '1 minute'))
               WHERE id = %s AND expires_at > now()
               RETURNING id""",
            (settings.report_expiry_minutes, report_id)).fetchone()
        return row is not None
