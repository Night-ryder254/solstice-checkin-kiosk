markdown
# Scope Delta Analysis — The Meridian Pivot

## Overview

This document analyzes the transition from the sprint's original deliverable (**Northstar Retail Co.** — polling-based inventory sync, Days 1–3) to the Day 4–5 pivot deliverable (**Solstice Events Co.** — webhook-driven check-in kiosk). Confirmed directly with the instructor: both deliverables stand independently. This is not a mechanism swap within one system, but a genuinely different client, domain, and required technology — the harder and more realistic form of a mid-sprint pivot.

---

## Baseline: Northstar Retail Co. (End of Day 3)

| Component | Status |
|---|---|
| Inventory source | Polling — mock warehouse API, 300s interval |
| Polling worker | `src/polling/worker.py` — implemented, tested |
| Inventory service | `src/core/inventory_service.py` — implemented, tested |
| Repository | `src/repository/inventory_repository.py` — implemented, tested |
| Query API | `GET /inventory/{product_id}` — implemented, tested |
| Webhook capability | Prototype only (`prototype_webhook_verify.py`) — HMAC verification proven, not part of the running Northstar app |
| Idempotency pattern | `ProcessedEvent` table + `apply_webhook_event()` scaffolded in anticipation of a future webhook path |
| Tests | 13 passing (7 unit service, 3 unit polling, 3 integration API) |
| Deployment | Local; pushed to GitHub |
| Status | **Complete, frozen, submitted as the "solved the previous" deliverable** — not modified after the pivot began |

## Pivot Trigger

Client-role handout received: Solstice Events Co.'s badge-printer vendor is deprecating its synchronous print API within 48 hours, with no deadline extension. The kiosk must move from a synchronous call-and-wait model to an asynchronous publish-to-queue-then-receive-webhook model, with UI state reflecting "pending" until confirmation, and duplicate-scan protection that holds even under out-of-order confirmation delivery.

Ambiguity was identified between this handout and the general assignment brief (which names Northstar specifically as the pivot's client). Rather than guess, this was raised directly with the instructor, who confirmed: **deliver the pivot (Solstice) *and* solve the previous (Northstar)** — both stand as separate, independent deliverables.

---

## Scope Delta Table

| Item | Original (Northstar) | New (Solstice) | Action | Reason | Impact |
|---|---|---|---|---|---|
| Client/domain | Retail inventory sync | Event check-in kiosk | **Replaced** | Instructor-confirmed genuine client reassignment, not a mechanism change | New codebase, new repository, new domain model — no shared code between the two |
| Update mechanism | Polling (5-min interval) | Async publish + webhook callback | **Replaced** | Vendor's synchronous print API deprecated with a 48h deadline | Required learning a new technology (message queue) rather than reusing polling knowledge |
| Message queue | None | Redis Streams (Redis Cloud) | **Added** | New unfamiliar technology required by the pivot brief | New publisher module, new local infra decision (hosted vs local Redis) |
| Webhook verification | Prototype only, unused in running app | Fully integrated, HMAC-verified | **Reused (upgraded from prototype to production)** | Day 1–2 prototype directly anticipated this need | Meaningful time savings — verification logic, raw-body-first lesson, and testing pattern all transferred directly |
| Idempotency pattern | `ProcessedEvent` table, webhook path unused | `ProcessedPrintJob` table, actively used | **Reused (pattern), newly applied** | Same idempotency requirement (avoid double-processing) appears in both domains | Design pattern reused; implementation is domain-specific (print jobs vs inventory events) |
| Duplicate-scan protection | N/A (no equivalent Northstar concept) | Check for any existing `CheckIn` record before publishing a new print job | **Added** | Explicit brief requirement — a re-scanned attendee must not trigger a second print | Single repository check in `scan_attendee()` covers both "already checked in" and "already has a job in flight" |
| UI | None (API-only, per scope decision) | Full kiosk UI: scan page, status page (auto-polling), staff dashboard, QR generation/scanning | **Added** | Kiosk software is inherently UI-driven; the brief's "must reflect pending state" requirement is fundamentally a UI requirement | New templating layer (Jinja2), no separate frontend framework, kept deliberately lightweight |
| State machine | N/A | `pending` → `checked_in`, enforced via `CheckInStatus` enum | **Added** | Core requirement: UI cannot show "Checked In" until webhook confirms | Enum-typed status column prevents invalid/typo'd states at the DB level |
| Testing | 13 tests (Northstar) | 6 tests (Solstice: unit service + integration webhook), covering valid signature, invalid signature, duplicate ignored, unknown attendee | **New test suite** | Different system requires its own coverage | Test count is lower than Northstar's due to tighter sprint timeline for the pivot (48h vs. original 3-day build), a deliberate trade-off — core paths (auth, idempotency, happy path, 404) are covered; broader edge-case coverage (e.g., malformed payload variations) was not exhaustively duplicated given time constraints |
| Deployment infra | Local SQLite, no external services | Local SQLite + hosted Redis Cloud (external dependency) | **Added** | Message queue requirement | New failure mode introduced: network dependency on Redis Cloud availability during grading/demo |

---

## Technical Impact

Introducing a hosted external dependency (Redis Cloud) is the most significant technical-impact item. It was a deliberate trade-off after two failed local installation attempts (Docker blocked by a virtualization/hypervisor conflict; Memurai failing during setup with no diagnosable error) — continuing to debug local infrastructure risked the 48-hour deadline more than accepting a network dependency did. This also has a secondary benefit: it more accurately models the brief's actual scenario, where the vendor's queue is genuinely external infrastructure, not something colocated with the kiosk application.

## Architectural Impact

The separation-of-concerns principle from Northstar (ingestion mechanism decoupled from business logic) was carried forward and validated as a transferable pattern: `CheckInService.apply_print_complete()` doesn't know whether it was called by the real webhook handler or the local print-completion simulation — both converge on identical logic, exactly mirroring how Northstar's `InventoryService.apply_update()` didn't care whether it was called by the polling worker or a webhook.

## Risks

- **Redis Cloud availability during demonstration/grading** — an external, free-tier hosted service is a single point of failure outside local control. Mitigated by using a stable provider and keeping the free-tier database active.
- **Simulated vendor completion** (a background task with an artificial delay, rather than a real vendor sandbox integration) — appropriate given no real vendor API existed to integrate against for this simulation, but means the webhook path, while fully real and independently testable, is triggered by simulated rather than genuinely external traffic in the demo flow.
- **Reduced test breadth on Solstice relative to Northstar** — a direct consequence of the compressed 48-hour timeline; core paths are covered, but the same exhaustive edge-case coverage Northstar received (11 test cases across polling failure modes, malformed data, etc.) was not fully replicated.

## Trade-offs and Decisions Made

1. **Hosted Redis over local Redis** — chosen after two failed local installation attempts, under time pressure; accepted a network dependency in exchange for eliminating local environment risk entirely.
2. **UI included, despite initial instinct to keep scope API-only** (as was done for Northstar) — reversed after recognizing that "must reflect pending state" is not meaningfully demonstrable without a visible UI; scope was still kept deliberately minimal (no frontend framework, no build step, server-rendered Jinja2 templates only).
3. **Simulated vendor callback via background task** rather than requiring a manual webhook trigger for every demo run — chosen to make the pivot's core requirement (async pending→confirmed flow) demonstrable hands-free and repeatably, while keeping the underlying webhook endpoint fully real, independently callable, and independently tested.
4. **Camera-based QR scanning added as a UX layer, with manual text entry retained as a mandatory fallback** — a real kiosk cannot depend on camera access always succeeding (permissions, lighting, hardware); the manual path ensures staff are never blocked.

## Testing Performed

- Redis Streams prototype: publish, consume, acknowledge, and idempotent group-creation handling — verified across two separate script runs.
- Redis Cloud connectivity — verified via direct `PING` before building any dependent code.
- Full check-in flow — scan → pending record created → print job published to Redis Stream (confirmed via `XRANGE` inspection) → simulated completion → webhook-equivalent state transition → dashboard reflects correct status.
- Webhook signature verification — valid signature accepted, invalid signature rejected (401), malformed payload rejected (422), duplicate print-job completion ignored, unknown attendee returns 404 — all covered by automated integration tests (6 passing).
- Duplicate-scan protection — manually verified that re-scanning an existing attendee returns the existing record without publishing a second print job; covered by an automated unit test.
- End-to-end UI verification — pending state rendered correctly, auto-refresh picked up the status change within the expected window, auto-redirect back to the scan screen functioned correctly, dashboard listed all three-plus test attendees with correct live status.

## Regression Results

Not applicable in the traditional sense — Solstice is a new system, not a modification of an existing one, so there is no prior Solstice behavior to regress against. Northstar's own test suite (13 tests) was re-verified as unaffected, since Solstice was deliberately built in a fully separate repository with zero shared code.

## Remaining Technical Debt

- Solstice's test suite covers core paths but not the same breadth of edge cases as Northstar's (e.g., no dedicated test for a Redis connection failure during publish, no test for a malformed webhook payload beyond a missing signature).
- The simulated vendor completion (`simulate_vendor_print_and_callback`) is a development/demo convenience and would need to be removed or feature-flagged before any real production use, in favor of genuinely waiting for the real vendor's callback.
- No authentication exists on the kiosk UI routes or dashboard — acceptable for a sprint simulation, not acceptable for a real deployment accessible beyond a trusted local network.
- IDE-level Jinja2 template lint warnings (VS Code flags `{% %}` syntax as invalid HTML) are cosmetic only and were consciously left unresolved given no functional impact, in favor of prioritizing higher-value remaining work under deadline pressure.

## Updated Backlog (Post-Sprint)

1. Replace simulated vendor completion with a real webhook integration test harness (e.g., a second local endpoint that genuinely calls back over HTTP rather than an in-process function call).
2. Add authentication/authorization to kiosk and dashboard routes.
3. Expand automated test coverage for Redis publish failures and malformed webhook payloads, matching Northstar's depth.
4. Move Redis Cloud credentials and webhook secrets to a proper secrets manager before any real deployment.
5. Add a Jinja2/template syntax extension to the dev environment to resolve cosmetic IDE warnings (low priority).
