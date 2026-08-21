import hmac
import hashlib
import logging
from fastapi import APIRouter, Request, HTTPException, Depends
from src.schemas.checkin import PrintCompleteEvent
from src.core.checkin_service import CheckInService
from src.core.dependencies import get_checkin_service
from src.config.settings import settings

router = APIRouter()
logger = logging.getLogger("webhook")


def verify_signature(raw_body: bytes, signature: str) -> bool:
    expected = hmac.new(settings.webhook_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


@router.post("/webhooks/print-complete")
async def receive_print_complete(
    request: Request,
    service: CheckInService = Depends(get_checkin_service),
):
    raw_body = await request.body()
    signature = request.headers.get("X-Signature")

    if not verify_signature(raw_body, signature):
        logger.warning("Rejected webhook: invalid signature")
        raise HTTPException(status_code=401, detail="Invalid signature")

    try:
        event = PrintCompleteEvent.model_validate_json(raw_body)
    except Exception as e:
        logger.warning(f"Rejected webhook: malformed payload ({e})")
        raise HTTPException(status_code=422, detail="Malformed payload")

    result = service.apply_print_complete(event)

    if result == "unknown_attendee":
        raise HTTPException(status_code=404, detail="Unknown attendee")

    return {"status": result}