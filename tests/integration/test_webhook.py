import hmac
import hashlib
import json
from datetime import datetime, timezone
from src.config.settings import settings


def sign(body: str) -> str:
    return hmac.new(settings.webhook_secret.encode(), body.encode(), hashlib.sha256).hexdigest()


def test_print_complete_valid_signature_checks_in(client, service):
    record, _ = service.scan_attendee("A3")

    payload = json.dumps({
        "print_job_id": record.print_job_id,
        "attendee_id": "A3",
        "completed_at": datetime.now(timezone.utc).isoformat(),
    })

    response = client.post(
        "/webhooks/print-complete",
        content=payload,
        headers={"X-Signature": sign(payload), "Content-Type": "application/json"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "checked_in"


def test_print_complete_invalid_signature_rejected(client):
    payload = json.dumps({"print_job_id": "x", "attendee_id": "A4", "completed_at": "2026-01-01T00:00:00Z"})

    response = client.post(
        "/webhooks/print-complete",
        content=payload,
        headers={"X-Signature": "bad-signature", "Content-Type": "application/json"},
    )

    assert response.status_code == 401


def test_print_complete_duplicate_ignored(client, service):
    record, _ = service.scan_attendee("A5")

    payload = json.dumps({
        "print_job_id": record.print_job_id,
        "attendee_id": "A5",
        "completed_at": datetime.now(timezone.utc).isoformat(),
    })
    headers = {"X-Signature": sign(payload), "Content-Type": "application/json"}

    first = client.post("/webhooks/print-complete", content=payload, headers=headers)
    second = client.post("/webhooks/print-complete", content=payload, headers=headers)

    assert first.json()["status"] == "checked_in"
    assert second.json()["status"] == "duplicate_ignored"


def test_print_complete_unknown_attendee_returns_404(client):
    payload = json.dumps({
        "print_job_id": "nonexistent",
        "attendee_id": "GHOST",
        "completed_at": "2026-01-01T00:00:00Z",
    })

    response = client.post(
        "/webhooks/print-complete",
        content=payload,
        headers={"X-Signature": sign(payload), "Content-Type": "application/json"},
    )

    assert response.status_code == 404