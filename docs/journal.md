# Learning & Blocker Journal — The Meridian Pivot

This journal covers two connected but distinct phases: the Day 1–3 build on **Northstar Retail Co.** (inventory sync, polling architecture, HMAC webhook prototype), and the Day 4–5 pivot to **Solstice Events Co.** (check-in kiosk, Redis Streams, async webhook confirmation) — a genuinely different client and domain, not a mechanism swap within the same system.

---

## Phase 1: Northstar Retail Co. — Original Build

### Entry 1 — Day 1–2 Prototype: Webhook Signature Verification (HMAC)
**Task:** Learn HMAC-based webhook signature verification as the assigned unfamiliar technology.
**Goal:** Build a small FastAPI prototype that accepts correctly signed requests and rejects incorrectly signed ones.
**What I did:** Built `prototype_webhook_verify.py` — a single endpoint that reads the raw request body, computes an HMAC-SHA256 signature using a shared secret, and compares it against an `X-Signature` header using `hmac.compare_digest`. Verified the design decision to compute the signature over the **raw request bytes**, not a re-parsed/re-serialized JSON object, since re-serialization can change byte-for-byte content (whitespace, key ordering) even when the "same" data is represented.
**Result:** Successful. Confirmed with curl: a correctly signed payload returned 200/verified; a deliberately mismatched signature returned 401.
**Lesson learned:** Signature verification must always use the exact raw bytes received, computed before any parsing occurs. This single lesson turned out to be directly reusable twice more later in the sprint (Northstar's real webhook, and Solstice's print-complete webhook).
**Next action:** Apply this exact pattern to the real Day 4 webhook implementation.

---

### Entry 2 — venv Activation Syntax in Git Bash
**Task:** Activate the Python virtual environment for the first time.
**Error/blocker:** `venv\Scripts\activate` failed with `bash: venvScriptsactivate: command not found`.
**Investigation:** Recognized that Git Bash (MINGW64) requires POSIX-style forward-slash paths, not Windows backslash syntax, even though the underlying OS is Windows.
**Fix:** Used `source venv/Scripts/activate` instead.
**Lesson learned:** Git Bash on Windows requires forward-slash paths regardless of the native OS path convention.

---

### Entry 3 — Packages Installed Outside the Active venv
**Task:** Verify that installed dependencies (FastAPI, uvicorn, etc.) were importable.
**Error/blocker:** `ModuleNotFoundError: No module named 'fastapi'` despite `(venv)` showing in the prompt.
**Investigation:** Compared `which python` output against the venv's actual path; checked `venv/Lib/site-packages` directly and found the packages were missing there.
**Finding:** The original `pip install` had run before the venv was correctly activated in that session, so packages were installed into the user-level Python instead.
**Fix:** Reinstalled explicitly using `venv/Scripts/python.exe -m pip install ...` to force installation into the correct interpreter regardless of which `pip` was resolved on PATH.
**Lesson learned:** A visible `(venv)` prompt does not guarantee that all previously-run installs actually targeted that venv — always verify with `pip show <package>` or check `site-packages` directly when in doubt.

---

### Entry 4 — Module Import Path When Running a Script Directly
**Task:** Run the polling worker as a standalone script.
**Error/blocker:** `ModuleNotFoundError: No module named 'src'` when running `python scripts/run_polling_worker.py`.
**Investigation:** Researched Python's `sys.path` behavior — running a script directly only adds the script's own containing folder to `sys.path`, not the project root, so absolute imports like `from src.polling.worker import ...` failed.
**Fix:** Ran the script as a module instead: `python -m scripts.run_polling_worker`, after adding `scripts/__init__.py` to make it a proper package. This uses the current working directory as the base for import resolution.
**Lesson learned:** Any script that imports from a project's `src/` package should be run with `python -m`, not executed directly, unless `sys.path` is explicitly adjusted at the top of the script.

---

### Entry 5 — In-Memory SQLite Thread Isolation in Tests
**Task:** Fix a failing integration test (`test_get_inventory_unknown_product_returns_404`) that failed while an adjacent test using the identical fixture passed.
**Error/blocker:** `sqlalchemy.exc.OperationalError: (sqlite3.OperationalError) no such table: inventory_items`.
**Initial assumption:** Table creation was somehow being skipped in the fixture setup.
**Investigation:** Read the full pytest traceback carefully rather than assuming — traced it to FastAPI's `TestClient`, which dispatches requests via `anyio.to_thread.run_sync`, meaning different test requests can execute on different worker threads. Researched SQLAlchemy's default pooling behavior for `sqlite:///:memory:`.
**Finding:** SQLAlchemy's default `SingletonThreadPool` for in-memory SQLite gives each thread its own **separate, isolated** in-memory database. A request handled on a different thread than the one that ran `Base.metadata.create_all()` would see a completely empty database — hence "no such table," despite the tables genuinely having been created moments earlier.
**Fix:** Set `poolclass=StaticPool` on the test engine, which forces all threads to share a single connection/database instead of one per thread.
**Lesson learned:** In-memory SQLite is not automatically shared across threads or connections. This matters specifically when the code under test (like `TestClient`) may execute across multiple threads — a subtlety that wouldn't appear with a file-based SQLite DB or in single-threaded test execution.

---

## Phase 2: The Pivot — Solstice Events Co.

### Entry 6 — Clarifying the Pivot Scope
**Task:** Determine whether the Day 4 pivot was a mechanism change within Northstar (polling→webhook, as originally briefed) or a genuinely separate client/system.
**Investigation:** Received a separate document ("Pivot Event — Client-Role Handout") describing Solstice Events Co., a check-in kiosk, and a sync→async badge-printer integration change — a completely different domain from Northstar. Cross-checked against the official assignment brief ("Evaluation Phase Week 2: The Meridian Pivot"), which named Northstar Retail Co. specifically, creating apparent ambiguity. Asked the instructor directly for clarification rather than guessing.
**Finding:** Instructor confirmed both deliverables were required independently: "deliver the pivot" (Solstice) **and** "solve the previous" (Northstar) — the pivot was not a refactor of Northstar, but a full second, unrelated system.
**Decision:** Kept Northstar fully intact, frozen, and complete as the "solved the previous" deliverable, and started Solstice as a completely new project in its own repository — deliberately not sharing code, folder, or Git history with Northstar, since the two represent genuinely separate clients per the confirmed brief.
**Lesson learned:** When a requirement is ambiguous or two sources of truth appear to conflict, the correct move is to ask directly rather than proceed on a guess — especially under a hard deadline where an incorrect assumption is costly to unwind later.

---

### Entry 7 — Local Redis Installation via Docker Failed (Virtualization)
**Task:** Install Redis locally to support the message-queue requirement of the pivot.
**Error/blocker:** Docker Desktop failed to start with "Virtualization support not detected."
**Investigation:** Ran `systeminfo` in PowerShell and checked the Hyper-V Requirements section — found `Virtualization Enabled In Firmware: Yes`, meaning the hardware/BIOS setting was actually fine, contradicting Docker's error message. Noted the presence of a VirtualBox Host-Only Ethernet Adapter (from earlier minikube/Kubernetes work), suggesting a likely conflict between VirtualBox's own hypervisor and Hyper-V/WSL2, which Docker Desktop depends on.
**Decision:** Rather than debug a hypervisor conflict of uncertain resolution time under a 48-hour pivot deadline, abandoned the Docker path and moved to a native alternative.
**Lesson learned:** An error message ("virtualization not detected") doesn't always describe the true root cause — always verify the underlying claim (in this case, via `systeminfo`) before accepting the tool's diagnosis at face value.

---

### Entry 8 — Memurai Installation Failed
**Task:** Install Memurai (native Windows Redis-compatible server) as an alternative to Docker.
**Error/blocker:** "Memurai Developer Setup Wizard ended prematurely because of an error" — no specific error detail provided by the installer.
**Decision:** After two consecutive failed local Redis installation attempts (Docker and Memurai), stopped pursuing local installation entirely rather than continuing to spend sprint time on infrastructure debugging with diminishing returns.
**Lesson learned:** When local infrastructure setup fails repeatedly under time pressure, switching to a hosted/managed alternative can be both faster to unblock and, in this case, more architecturally appropriate — a real vendor message queue (as described in the Solstice brief) would genuinely be a remote, vendor-hosted service, not something running on the kiosk's own machine.

---

### Entry 9 — Redis Cloud Connection: Malformed Host String
**Task:** Verify connectivity to a newly created Redis Cloud free-tier instance from Python.
**Error/blocker:** `redis.exceptions.ConnectionError: Error 11001 connecting to <host>:18713:12345. getaddrinfo failed.`
**Investigation:** Noticed the connection error showed **two port numbers** appended to the host — `:18713:12345` — indicating the `.env`'s `REDIS_HOST` value already had a port embedded in the hostname string, while `REDIS_PORT` still held an unrelated placeholder value.
**Fix:** Went back to the Redis Cloud dashboard, correctly split the displayed `host:port` endpoint into the two separate `.env` fields — hostname only in `REDIS_HOST`, port only in `REDIS_PORT`.
**Lesson learned:** When copying a combined `host:port` string from a dashboard into separate configuration fields, always verify the split was done correctly — this class of error (concatenated/duplicated values) can produce confusing symptoms (like a "double port" in the error) that are easy to misdiagnose as a deeper network issue.

---

### Entry 10 — `redis` Package Installed Outside the venv (Recurrence)
**Task:** Import the `redis` package after installing it.
**Error/blocker:** `ModuleNotFoundError: No module named 'redis'`, with the traceback showing an unrelated install path (`AppData\Roaming\Python\Python313`) once the connectivity test was retried.
**Investigation:** Same class of issue as Entry 3 (Northstar) — recognized the pattern immediately from prior experience.
**Fix:** Reinstalled explicitly with `venv/Scripts/python.exe -m pip install redis` to force the correct interpreter.
**Lesson learned:** This recurring pattern (across two separate projects) suggests a standing habit worth adopting: verify `where python` / `where pip` at the start of any new terminal session before installing anything, rather than discovering the mismatch only after an import fails.

---

### Entry 11 — Redis Streams Prototype (Day 1-Style, for the Pivot)
**Task:** Learn Redis Streams (`XADD`, `XGROUP`, `XREADGROUP`, `XACK`) as the new unfamiliar technology required by the pivot.
**Goal:** Build a working prototype proving publish, consumer-group creation, consumption, and acknowledgment all function correctly.
**What I did:** Built `prototype_redis_stream.py`. Created a consumer group with `mkstream=True`, handled the `BUSYGROUP` error case (group already exists) explicitly rather than letting it crash on a second run, published a test message with `XADD`, consumed it with `XREADGROUP`, and acknowledged it with `XACK`.
**Result:** Successful on first run (group created, message published/consumed/acked) and successful on a second run (correctly detected the existing group via the `BUSYGROUP` exception, then published/consumed/acked a new message with a different, later ID).
**Lesson learned:** Consumer groups provide acknowledgment tracking that plain `XREAD` lacks — this is critical for not silently losing a message if a consumer crashes mid-processing, which directly maps to the real requirement that a print job must never be silently dropped.

---

### Entry 13 — TypeError: unhashable type: 'dict' on Every Template Render
**Task:** Render the kiosk's first HTML page (`scan.html`) via FastAPI's `Jinja2Templates`.
**Error/blocker:** `TypeError: unhashable type: 'dict'`, occurring on every single request to any templated route, with the traceback rooted deep inside Jinja2's internal `LRUCache.__getitem__`, not in application code.
**Initial investigation:** Suspected a jinja2 version issue. Checked installed versions with `pip show jinja2 starlette fastapi` — found `jinja2==3.1.6`, `starlette==1.6.0`, `fastapi==0.141.1`, all reportedly "latest." Attempted `pip install --upgrade jinja2 starlette fastapi`, which reported everything already satisfied — ruling out "just upgrade" as a fix.
**Further investigation:** Tried pinning `jinja2` down to `3.1.4`, which did not resolve the error, ruling out jinja2 as the actual root cause despite it appearing directly in the traceback.
**Finding:** The real root cause was `starlette==1.6.0` — an unusually high version number inconsistent with starlette's typical 0.3x/0.4x release lineage, suggesting a broken or mismatched package resolution during installation.
**Fix:** Explicitly pinned `starlette==0.41.3`, which resolved the error immediately.
**Lesson learned:** Don't assume the first plausible culprit is the actual cause just because it appears directly in the traceback — the true source can be a package that only appears indirectly in the call chain (in this case, the version-mismatched caller, not the callee). Also: an unusually high version number for a well-known library can itself be a signal that something went wrong during dependency resolution.

---

### Entry 14 — `main.py` Router Not Wired After Editing kiosk.py
**Task:** Access the newly built kiosk scan page at `/`.
**Error/blocker:** `{"detail":"Not Found"}` — a plain 404, meaning no route existed for `/` at all.
**Investigation:** Verified `src/templates/` contained all four expected template files, and confirmed the router file (`kiosk.py`) had the correct route definitions. Checked `src/main.py` directly with `cat`.
**Finding:** `main.py` was missing the `from src.api import kiosk` import and `app.include_router(kiosk.router)` line — the router existed but had never been registered with the FastAPI app.
**Fix:** Added the missing import and `include_router` call.
**Lesson learned:** A 404 on a route that "should exist" is often not a routing logic bug at all, but a registration omission — checking `main.py`'s router wiring should be an early, not late, diagnostic step.

---

### Entry 15 — UNIQUE Constraint Violation on Re-Scan
**Task:** Re-test the check-in flow during iterative development.
**Error/blocker:** `sqlite3.IntegrityError: UNIQUE constraint failed: check_ins.attendee_id` when submitting a check-in for an attendee ID that had already been used in an earlier test run.
**Investigation:** Confirmed that `scan_attendee()`'s application-level duplicate check (`self.repo.get(attendee_id)` before insert) is the intended safeguard against this — the error indicated a code path or test sequencing where that check either hadn't yet been exercised correctly, or occurred against an already-existing row created before the current guard logic was in place.
**Lesson learned:** SQLite's `UNIQUE` constraint acted as a correct backstop even though it surfaced as a raw database error rather than a clean application-level message — a good reminder that defense-in-depth (both an application check and a DB-level constraint) is valuable, since the DB constraint caught what the application check, in this instance, did not intercept first.

---

## Summary

Across both phases, the recurring theme in troubleshooting was **verifying assumptions directly rather than guessing** — checking `site-packages` contents instead of trusting a `(venv)` prompt, running `systeminfo` instead of accepting Docker's stated error, reading full tracebacks to find where an error actually originates rather than where it's first visible, and asking the instructor directly when two sources of truth about the pivot scope appeared to conflict. The technical skills gained (HMAC webhook verification, Redis Streams with consumer groups) were both genuinely new and both directly load-bearing in the final architecture, not academic exercises set aside after Day 1–2.
