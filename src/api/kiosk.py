from fastapi import APIRouter, Request, Form, Depends, BackgroundTasks
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import select
import qrcode
import io
from src.core.checkin_service import CheckInService, simulate_vendor_print_and_callback
from src.core.dependencies import get_checkin_service
from src.repository.db import get_db
from src.repository.models import CheckIn

router = APIRouter()
templates = Jinja2Templates(directory="src/templates")


@router.get("/", response_class=HTMLResponse)
def scan_page(request: Request):
    return templates.TemplateResponse("scan.html", {"request": request})


@router.post("/checkin")
def submit_checkin(
    background_tasks: BackgroundTasks,
    attendee_id: str = Form(...),
    service: CheckInService = Depends(get_checkin_service),
):
    record, created = service.scan_attendee(attendee_id.strip())

    if created:
        background_tasks.add_task(
            simulate_vendor_print_and_callback,
            attendee_id.strip(),
            record.print_job_id,
        )

    return RedirectResponse(url=f"/status/{attendee_id.strip()}", status_code=303)


@router.get("/status/{attendee_id}", response_class=HTMLResponse)
def status_page(
    request: Request,
    attendee_id: str,
    service: CheckInService = Depends(get_checkin_service),
):
    record = service.repo.get(attendee_id)
    return templates.TemplateResponse("status.html", {
        "request": request,
        "attendee_id": attendee_id,
        "record": record,
    })


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(request: Request, db: Session = Depends(get_db)):
    records = db.execute(select(CheckIn).order_by(CheckIn.updated_at.desc())).scalars().all()
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "records": records,
    })


@router.get("/qr/{attendee_id}")
def generate_qr(attendee_id: str):
    img = qrcode.make(attendee_id)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")