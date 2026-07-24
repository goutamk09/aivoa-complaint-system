# Phase 3 — Draft Sessions + AI Co-Pilot Chat Panel

## What we built

**Backend — new `drafts` domain** (`backend/app/drafts/`):
- `DraftSession` model — a *separate* table from `complaints`, with the same domain
  fields (all nullable) plus a `chat_history` JSON column
  (`[{role, content, at}, ...]`).
- API: `POST /drafts` (start), `GET /drafts/{id}`, `PATCH /drafts/{id}` (partial field
  update), `POST /drafts/{id}/messages` (send a chat message), `POST /drafts/{id}/save`
  (validate required fields → create the real `Complaint` → delete the draft).
- `send_message` is a **deliberate stub** in this phase: it logs the user's message and
  appends a placeholder assistant reply. Phase 4 replaces only the inside of this method
  with a real LangGraph/Groq call — the API contract (request/response shape) does not
  change, so nothing built on top of it in the frontend has to change either.
- New Alembic migration (`8d90ae89a6af_create_draft_sessions_table.py`) — hand-adjusted
  to pass `create_type=False` on the reused `complaint_severity` Postgres enum, since
  Alembic's autogenerate naively tries to `CREATE TYPE` it a second time.
- 6 new tests (13 total across the backend now).

**Frontend — new `drafts` feature** (`frontend/src/features/drafts/`):
- `draftSlice` — Redux state for the one active draft: `startDraft`, `sendChatMessage`,
  `updateDraftFields`, `saveDraft` thunks.
- `ChatPanel` — the right-hand AI Co-Pilot: message history + input, auto-starts a draft
  on first send.
- `DraftForm` — the left-hand form, now reading from and writing to the draft (not a
  local-only form): every field syncs to the backend on blur, so whatever the AI does to
  the draft (from Phase 4 on) and whatever the human edits by hand hit the same
  `PATCH /drafts/{id}` path.
- `RiskAssessmentCard` — shows severity/priority/next action/reasoning once populated;
  currently always shows the "not yet assessed" placeholder, honestly, since nothing
  populates those fields until Phase 4.
- `App.tsx` now has two tabs: **Log New Complaint** (the draft workspace — form + chat,
  matching the demo video's layout) and **All Complaints** (Phase 2's list, unchanged).

## Why these choices

- **A separate `draft_sessions` table, not a `status='draft'` complaint row.** This was
  the single biggest architectural call flagged when we first watched the demo video:
  the AI operates on something that isn't a real QMS record yet. Keeping it a separate
  table means a half-finished, AI-hallucinated draft can never show up in complaint
  history, audit trail, or trend reports — only `POST /drafts/{id}/save` (with its
  required-field check) creates the audit-trailed record.
- **Ship the chat plumbing before the intelligence.** Building the full round trip (chat
  UI → API → DB → back to UI) with a stub reply first means Phase 4 is a pure
  "swap the LLM in" step, not a simultaneous UI-and-AI build — much easier to debug
  either half in isolation.
- **One field-update path for both human and AI edits.** `DraftForm`'s manual `onBlur`
  sync calls the exact same `PATCH /drafts/{id}` that Phase 4/5's AI tools will call
  internally. There's no special-cased "AI edit" vs. "human edit" code path — which
  matters because the demo's "Edit Complaint" tool needs to correct one field without
  disturbing others, exactly like a human fixing a typo would.

## How to run it

Same as Phase 1/2 — no new setup steps, just a new migration to apply:

```bash
cd complaint-system/backend
source .venv/bin/activate
alembic upgrade head        # picks up draft_sessions
uvicorn app.main:app --reload --port 8000
```
```bash
cd complaint-system/frontend
npm run dev
```
Open **http://localhost:5173** — you land on "Log New Complaint" by default.

## How to test it

**Automated:**
```bash
cd complaint-system/backend && source .venv/bin/activate && pytest -v   # 13 passed
cd complaint-system/frontend && npx tsc -b                              # clean
```

**Manual (already performed in this session, in a real browser):**
1. Typed a complaint description into the AI Co-Pilot input and hit Send — a draft was
   auto-created, the user message and the stub assistant reply both appeared in the chat
   history.
2. Filled in Product name, Batch number, Customer name, Description by hand in the left
   form (the fallback path, since no AI extraction exists yet) — each field persisted to
   the draft on blur (verified via the backend logs / by re-fetching the draft).
3. Clicked **Save Complaint** — the draft was validated, converted into a real
   `Complaint` row, the app switched to the "All Complaints" tab, and the new row
   appeared at the top of the table.
4. Confirmed via `psql` that the draft row was deleted after saving and the complaint row
   exists with all fields intact.

**API-level (via `curl`, also run this session):**
```bash
DRAFT_ID=$(curl -s -X POST http://localhost:8000/drafts | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")
curl -s -X POST http://localhost:8000/drafts/$DRAFT_ID/messages -H "Content-Type: application/json" \
  -d '{"content": "Apollo Pharmacy reported discolored capsules in amoxicillin capsules 500 mg"}'
curl -s -X POST http://localhost:8000/drafts/$DRAFT_ID/save   # expect 422 — required fields missing
curl -s -X PATCH http://localhost:8000/drafts/$DRAFT_ID -H "Content-Type: application/json" \
  -d '{"product_name":"Amoxicillin Capsules 500mg","batch_number":"BMX24601","customer_name":"Apollo Pharmacy","description":"Discolored capsules."}'
curl -s -X POST http://localhost:8000/drafts/$DRAFT_ID/save   # expect 201 — real complaint created
```

## Verified in this session

- Full chat round trip in a real browser: message sent → draft auto-created → stub
  reply rendered.
- Full manual-fill → Save → tab-switch → list-refresh flow, confirmed against real
  Postgres via `psql`.
- `pytest -v` → 13/13 passed. `tsc -b` → clean.
