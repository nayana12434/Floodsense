from fastapi import APIRouter, HTTPException
from ..schemas import ReportCreate
from ..database.repositories import create_report, list_active_reports, confirm_report
router = APIRouter()

@router.get("/reports")
def reports():
    return list_active_reports()

@router.post("/reports")
def add_report(payload: ReportCreate):
    try:
        return create_report(payload.lat, payload.lon, payload.description)
    except Exception as exc:
        raise HTTPException(503, f"Report storage unavailable: {type(exc).__name__}")

@router.post("/reports/{report_id}/confirm")
def confirm(report_id: int):
    if not confirm_report(report_id):
        raise HTTPException(404, "Report not found or expired")
    return {"ok": True}
