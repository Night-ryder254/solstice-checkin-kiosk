# Solstice Events — Check-In Kiosk

An asynchronous, webhook-driven attendee check-in system built for Solstice Events Co.'s multi-day tech conference, replacing a deprecated synchronous badge-printer integration.

Built as the **Day 4–5 pivot deliverable** for The Meridian Pivot sprint simulation — a deliberately different client and domain from the sprint's original spec (Northstar Retail Co.'s inventory sync), representing a genuine mid-sprint reassignment rather than a mechanism swap within the same system.

## Business Problem

Staff scan an attendee's QR code at check-in. The badge-printer vendor's synchronous REST API — where the kiosk called the printer and waited for an immediate success response — is being deprecated. The kiosk must instead publish a print request to the vendor's message queue and expose its own webhook endpoint to receive a callback once printing actually completes. The UI must reflect a **pending** state until that confirmation arrives, and duplicate scans must never trigger a second print job — even if confirmations arrive out of order.

## Architecture

Kiosk UI (scan QR)
│
▼
POST /checkin/{attendee_id}
│
├── Already has a record? → return existing status, no new job
│
▼
Create CheckIn record (status=pending)
│
▼
Publish print job → Redis Stream
│
▼
UI shows "Pending…" (polls for status)

--- vendor side (simulated) ---

Print job consumed → job "completes" → vendor calls back
│
▼
POST /webhooks/print-complete
│
├── Verify HMAC signature
├── Validate payload
├── Idempotency check (print_job_id already processed?)
│
▼
CheckInService.apply_print_complete()
│
▼
CheckIn status → checked_in
│
▼
UI auto-updates → auto-returns to scan screen


The core design principle: **the ingestion mechanism (queue publish / webhook receive) is fully decoupled from business logic.** `CheckInService` doesn't know or care whether a completion came from a real vendor webhook or the local simulation — both paths converge on `apply_print_complete()`.

### Components

| Component | Responsibility |
|---|---|
| `src/queue/publisher.py` | Publishes print job requests to a Redis Stream |
| `src/webhooks/print_complete.py` | Receives vendor completion callbacks, HMAC-verified |
| `src/core/checkin_service.py` | Business logic: scan handling, idempotent completion, print simulation |
| `src/repository/checkin_repository.py` | Data access layer |
| `src/repository/models.py` | `CheckIn` and `ProcessedPrintJob` (idempotency) tables |
| `src/api/kiosk.py` | Scan page, status page, dashboard, QR generation |
| `src/schemas/checkin.py` | Pydantic models for check-in state and webhook payloads |

## Technology Stack

- **Backend:** Python 3.13 + FastAPI
- **Message queue:** Redis Streams (Redis Cloud, hosted free tier)
- **Database:** SQLite via SQLAlchemy ORM
- **Templating:** Jinja2 (server-rendered UI, no frontend framework)
- **QR generation:** `qrcode`
- **QR scanning (camera):** `html5-qrcode` (CDN, client-side)
- **Testing:** Pytest + FastAPI TestClient

## Why Redis Streams

Redis Streams (`XADD`/`XREADGROUP`/`XACK`) were chosen over a plain Redis list because consumer groups provide message acknowledgment — a print job isn't considered "handled" until explicitly acked, giving at-least-once delivery semantics. This matters directly: a print job must not silently disappear if a consumer fails mid-processing.

## Why Redis Cloud (hosted) instead of local Redis

Local Redis installation was attempted via Docker (blocked by a Hyper-V/VirtualBox virtualization conflict) and Memurai (installer failed with no actionable error). Rather than lose sprint time debugging local infrastructure, a hosted Redis Cloud free-tier instance was used instead. This also better models the real scenario described in the brief — the vendor's message queue is genuinely external infrastructure, not something running on the kiosk's own machine.

## Project Structure

solstice-checkin-kiosk/
src/
api/ # kiosk UI routes, QR generation
core/ # check-in service (business logic)
repository/ # DB models, session, repository
queue/ # Redis Streams publisher
webhooks/ # print-complete webhook receiver
schemas/ # Pydantic models
config/ # settings
templates/ # Jinja2 HTML templates
tests/
unit/ # isolated service-layer tests
integration/ # full HTTP stack tests (webhook, etc.)
docs/
journal.md # Learning & Blocker Journal
scope-delta.md # Scope Delta Analysis (Northstar → Solstice pivot)
prototype_redis_stream.py # Day 1-2 standalone Redis Streams prototype
.env.example
requirements.txt


## Setup Instructions

```bash
git clone <repo-url>
cd solstice-checkin-kiosk
python -m venv venv
source venv/Scripts/activate      # Git Bash on Windows
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with real Redis Cloud credentials and a webhook secret.

## Environment Variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | SQLAlchemy connection string (default: local SQLite) |
| `WEBHOOK_SECRET` | Shared secret for HMAC print-complete webhook verification |
| `REDIS_HOST` | Redis Cloud hostname (host only, no port) |
| `REDIS_PORT` | Redis Cloud port |
| `REDIS_PASSWORD` | Redis Cloud password |
| `PRINT_STREAM_NAME` | Redis Stream key used for print job requests |

## Running Locally

```bash
uvicorn src.main:app --reload
```

Visit `http://localhost:8000/` for the scan page, `http://localhost:8000/dashboard` for the staff dashboard.

## Running Tests

```bash
pytest -v
```

Note: integration tests exercise the real Redis Cloud connection (not mocked), so they require network access and valid `.env` credentials.

## API Documentation

### `GET /`
Kiosk scan page — manual entry or camera-based QR scan.

### `POST /checkin`
Form submission. Creates a pending check-in and publishes a print job (unless the attendee already has a record). Redirects to `/status/{attendee_id}`.

### `GET /status/{attendee_id}`
Shows current check-in status. Auto-refreshes while pending; auto-redirects to `/` once checked in.

### `POST /webhooks/print-complete`
Vendor callback. Requires `X-Signature` header (HMAC-SHA256 over the raw request body, using `WEBHOOK_SECRET`).

**Request body:**
```json
{"print_job_id": "uuid", "attendee_id": "A1", "completed_at": "2026-08-21T10:00:00Z"}
```

**Responses:** `{"status": "checked_in"}` · `{"status": "duplicate_ignored"}` · `404` for unknown attendee · `401` for invalid signature.

### `GET /dashboard`
Staff view of all recorded check-ins with live status.

### `GET /qr/{attendee_id}`
Generates a QR code PNG encoding the attendee ID (simulates a badge).

## Troubleshooting

- **`command not found` for `pytest`/`uvicorn`:** activate the venv — `source venv/Scripts/activate`.
- **`TypeError: unhashable type: 'dict'` on any template render:** version incompatibility between `starlette` and `jinja2`. Fixed by pinning `starlette==0.41.3`.
- **`ModuleNotFoundError: No module named 'src'` in tests:** ensure `pytest.ini` with `pythonpath = .` exists at the project root.
- **Redis `ConnectionError` / `getaddrinfo failed`:** check `.env` — `REDIS_HOST` must be the hostname only; don't include the port in that field.

## Known Limitations

- The vendor's actual print completion is simulated (a background task with an artificial delay) rather than integrating a real printer vendor sandbox — appropriate given no real vendor API was available for this simulation.
- No authentication on kiosk UI routes (out of scope for this sprint).
- Camera-based QR scanning requires HTTPS or `localhost` per browser security policy.

## Pivot / Sprint Notes

This project represents the Day 4–5 pivot deliverable. Unlike a same-system mechanism swap, this pivot introduced an entirely new client, domain, and required technology (Redis Streams) — see `docs/scope-delta.md` for the full analysis, and `docs/journal.md` for the Day 1–2 independent learning log and real blockers encountered during the build.