import secrets

from fastapi import APIRouter, Header, HTTPException

from ..config import settings
from ..database.repositories import cleanup_expired_reports

router = APIRouter()


@router.get("/maintenance/cleanup")
def cleanup_reports(authorization: str | None = Header(default=None)):
    """Delete expired reports when invoked by the configured Vercel Cron job."""
    expected = settings.cron_secret

    if not expected:
        raise HTTPException(
            status_code=503,
            detail="Scheduled cleanup is not configured",
        )

    supplied = authorization or ""
    expected_header = f"Bearer {expected}"

    if not secrets.compare_digest(supplied, expected_header):
        raise HTTPException(status_code=401, detail="Unauthorized")

    deleted = cleanup_expired_reports()
    return {"ok": True, "deleted": deleted}
