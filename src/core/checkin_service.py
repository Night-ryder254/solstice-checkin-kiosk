import logging
from datetime import datetime, timezone
from src.repository.checkin_repository import CheckInRepository
from src.queue.publisher import publish_print_job
from src.schemas.checkin import PrintCompleteEvent

logger = logging.getLogger("checkin_service")

class CheckInService:
    def __init__(self, repo: CheckInRepository):
        self.repo = repo

    def scan_attendee(self, attendee_id: str):
        """
        Handles a QR scan. Returns the CheckIn record and whether a new
        print job was actually created (False if attendee was already
        checked in or already has a pending job).
        """
        existing = self.repo.get(attendee_id)

        if existing is not None:
            logger.info(f"Attendee {attendee_id} already has a record (status={existing.status}); no new print job")
            return existing, False

        print_job_id = publish_print_job(attendee_id)
        record = self.repo.create_pending(attendee_id, print_job_id, datetime.now(timezone.utc))
        logger.info(f"Published print job {print_job_id} for attendee {attendee_id}")
        return record, True

    def apply_print_complete(self, event: PrintCompleteEvent) -> str:
        """
        Called by the webhook handler once signature/payload validation
        has already passed. Returns a status string.
        """
        if self.repo.print_job_already_processed(event.print_job_id):
            logger.info(f"Duplicate print completion ignored: {event.print_job_id}")
            return "duplicate_ignored"

        record = self.repo.get(event.attendee_id)
        if record is None:
            logger.warning(f"Print completion for unknown attendee: {event.attendee_id}")
            return "unknown_attendee"

        self.repo.mark_checked_in(event.attendee_id, event.completed_at)
        self.repo.mark_print_job_processed(event.print_job_id, datetime.now(timezone.utc))
        logger.info(f"Attendee {event.attendee_id} checked in via print job {event.print_job_id}")
        return "checked_in"