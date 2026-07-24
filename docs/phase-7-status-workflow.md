# Phase 7 — Modify Extracted Data Coverage + Status Workflow

## What we built

**Modify Extracted Data (coverage, not new code):** the demo video's fourth AI tool —
correcting fields after document extraction — was already implemented as a side effect
of Phases 5/6 sharing one extraction pipeline. This phase adds explicit test coverage
naming that scenario directly
(`test_modify_extracted_data_via_chat_after_upload`), so it's not just an implicit
consequence of other tests but a first-class, intentionally-verified behavior.

**Status workflow (new):**
- `ComplaintService.update_complaint` now enforces one rule: **Closed is terminal.**
  Once a complaint's status is `closed`, no further status change is accepted — a 422
  with a clear message. This is deliberately the *only* rule; the assignment's lifecycle
  (New → Under Investigation → Root Cause Identified → CAPA Assigned → Closed) is not
  otherwise enforced as strict linear order, since a real QA reviewer may legitimately
  jump straight to CAPA Assigned for a well-understood recurring issue, or move a
  misclassified complaint back a step.
- Frontend: clicking a row in the complaints list now opens a **Complaint Detail** view
  (`ComplaintDetail.tsx`) — full fields, the AI risk assessment, and a row of status
  buttons that PATCH the complaint's status directly. The current status is highlighted;
  all buttons disable once the complaint is closed, with an explanatory message instead
  of a dead click.
- 4 new backend tests: full transition sequence, the terminal-state rejection, a sanity
  check that re-sending the *same* status on a closed complaint doesn't spuriously fail,
  and status-filtered listing.

## Why "closed is terminal" and nothing stricter

This mirrors real QMS practice directly: a closed complaint is a filed regulatory
record — the audit trail (`created_at`/`updated_at`, plus this system's status history if
extended later) is what proves to an auditor the investigation happened in a particular
order, not a hard constraint on the *software* preventing every out-of-order click. Real
investigations are non-linear (new information can send a "root cause identified"
complaint back to "under investigation"); the one thing that should never happen is
reopening something already closed and signed off. Enforcing more than that in code would
be second-guessing a human QA reviewer's judgment call with no clear regulatory basis for
this assessment's scope.

## Verified in this session

**Automated** (all 32 backend tests, including 4 new ones for this phase):
```bash
cd complaint-system/backend && source .venv/bin/activate && pytest -v
```

**Browser** (screenshots taken this session): created a fresh complaint via the API,
opened it from the "All Complaints" list by clicking its row, walked its status through
New → Under Investigation → Closed by clicking the status buttons (confirmed
`updated_at` bumped each time), confirmed all status buttons disable once closed with
the "can't be reopened" message shown, navigated back to the list and confirmed it shows
"Closed" — full round trip through Redux → API → Postgres → UI.

## How to run / test it

Same servers as before — no new setup.

```bash
cd complaint-system/backend && source .venv/bin/activate && pytest -v   # 32 passed
cd complaint-system/frontend && npx tsc -b                              # clean
```

Manual: open `http://localhost:5173`, go to "All Complaints", click any row, click
through the status buttons, confirm the terminal-state lock after "Closed".
