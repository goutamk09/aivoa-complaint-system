# Phase 8 — Bonus AI Features

Chose two of the assignment's suggested bonus features: **Completeness Checker** and
**Duplicate Complaint Detection**. (Complaint Summary and AI Risk Classification are
effectively already covered by the risk-assessment node from Phase 4 — severity,
priority, and reasoning are a form of both.)

## What we built

- **Completeness Checker** (`app/ai/completeness_checker.py`) — LLM-based. Given the
  draft's current fields, asks Groq to judge whether there's *actually enough
  information* to start a real investigation — not just "are the fields non-empty"
  (that's already enforced deterministically at save-time), but "is the description
  specific enough to be useful." Returns a 0–100 score, a list of genuinely useful
  missing items (e.g. "exact date the defect was first noticed", "whether other batches
  were affected"), and a short note. `GET /drafts/{id}/completeness`.
- **Duplicate Complaint Detection** (`app/complaints/duplicate_detection.py`) —
  **deliberately not LLM-based.** An exact batch-number match against existing
  complaints is an unambiguous, deterministic signal — two records referencing the same
  lot number are either the same event or a data-entry error, and a regulated QMS
  shouldn't hand that call to a probabilistic model when a plain SQL query answers it
  correctly every time. A same-product+customer match (different batch) is a weaker
  signal, surfaced at "medium" confidence as a suggestion to look closer, not an
  auto-flag. `GET /drafts/{id}/duplicates`.
- Frontend: `InsightsPanel.tsx` — a "🔍 Check completeness & duplicates" button beneath
  the risk assessment card, showing a color-coded completeness score + missing-items
  list, and any duplicate matches with their confidence level and reason.
- 5 new tests (37 total): completeness endpoint (mocked LLM boundary), and all three
  duplicate-detection cases (no match, exact batch match, same product+customer match).

## Why one bonus feature is LLM-based and the other isn't

This is a deliberate, not accidental, split — worth stating explicitly in the demo video
and interview. Completeness is inherently a judgment call about whether *prose* is
useful, which only a language model can assess. Duplicate detection on structured fields
(batch numbers) is a fact a database can answer exactly; using an LLM for it would add
latency, cost, and a non-zero chance of being *wrong* about something that shouldn't ever
be ambiguous in an audit-trailed regulatory system. "Use AI where judgment is genuinely
required, not everywhere it's technically possible" is itself the point being
demonstrated.

## Verified live, against the real Groq API and real Postgres data (this session)

- Completeness Checker: a vague message ("there is a problem with some tablets") scored
  **10/100** with a full list of missing essentials; a detailed one (product, batch,
  customer, quantity, defect all mentioned) scored **60/100**, correctly still flagging
  genuinely deeper gaps (date noticed, photographic evidence, other-batch impact) rather
  than just checking boxes.
- Duplicate Detection: created a real complaint with batch `BMX24601`, then started a
  new draft with the same batch number — got back a **high-confidence** match against
  the real saved row; a different draft with the same product+customer but a different
  batch number correctly came back **medium-confidence**.
- Browser: sent a chat message referencing an existing batch number, clicked "Check
  completeness & duplicates," and saw both results render correctly — screenshot
  confirms the completeness score (20/100, real vague-complaint scenario) and the
  duplicate match card (red border = high confidence) both appearing live.

## How to run / test it

Same servers, no new setup.

```bash
cd complaint-system/backend && source .venv/bin/activate && pytest -v   # 37 passed
cd complaint-system/frontend && npx tsc -b                              # clean
```

Manual: in "Log New Complaint," send a message, then click "🔍 Check completeness &
duplicates" beneath the risk assessment card.

## Verified in this session

- `pytest -v` → 37/37 passed.
- `tsc -b` → clean.
- Both bonus features exercised against the real Groq API and real Postgres data, in
  the browser, with screenshots confirming correct rendering.
