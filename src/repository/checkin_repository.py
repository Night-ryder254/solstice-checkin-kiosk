from sqlalchemy.orm import Session
from src.repository.models import CheckIn, CheckInStatus, ProcessedPrintJob
from datetime import datetime

class CheckInRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, attendee_id: str) -> CheckIn | None:
        return self.db.get(CheckIn, attendee_id)

    def create_pending(self, attendee_id: str, print_job_id: str, updated_at: datetime) -> CheckIn:
        record = CheckIn(
            attendee_id=attendee_id,
            status=CheckInStatus.PENDING,
            print_job_id=print_job_id,
            updated_at=updated_at,
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def mark_checked_in(self, attendee_id: str, updated_at: datetime) -> CheckIn | None:
        record = self.db.get(CheckIn, attendee_id)
        if record is None:
            return None
        record.status = CheckInStatus.CHECKED_IN
        record.updated_at = updated_at
        self.db.commit()
        self.db.refresh(record)
        return record

    def print_job_already_processed(self, print_job_id: str) -> bool:
        return self.db.get(ProcessedPrintJob, print_job_id) is not None

    def mark_print_job_processed(self, print_job_id: str, processed_at: datetime):
        self.db.add(ProcessedPrintJob(print_job_id=print_job_id, processed_at=processed_at))
        self.db.commit()