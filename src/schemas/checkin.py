from pydantic import BaseModel
from datetime import datetime
from src.repository.models import CheckInStatus

class CheckInResponse(BaseModel):
    attendee_id: str
    status: CheckInStatus
    print_job_id: str | None
    updated_at: datetime

class PrintCompleteEvent(BaseModel):
    print_job_id: str
    attendee_id: str
    completed_at: datetime