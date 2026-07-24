# Architecture

## System overview

```
┌─────────────────────────────┐
│   React + Redux Frontend    │   Vite, Redux Toolkit, Axios, Google Inter
│   (localhost:5173 / :8080)  │
└──────────────┬──────────────┘
               │ REST (JSON + multipart)
               ▼
┌─────────────────────────────────────────┐
│           FastAPI Backend                 │
│  ┌─────────────────────────────────────┐ │
│  │ app/complaints  — committed QMS      │ │
│  │   records: model, schemas, repo,     │ │
│  │   service, router                    │ │
│  ├───────────────────────────────────────┤ │
│  │ app/drafts      — AI-editable draft  │ │
│  │   sessions: model, schemas, repo,    │ │
│  │   service, router, document_extraction│ │
│  ├───────────────────────────────────────┤ │
│  │ app/ai          — LangGraph graph,   │ │
│  │   Groq client, prompts, completeness │ │
│  │   checker (no DB access)             │ │
│  ├───────────────────────────────────────┤ │
│  │ app/core        — config, logging,   │ │
│  │   exceptions, health                 │ │
│  ├───────────────────────────────────────┤ │
│  │ app/shared/db   — Base, mixins,      │ │
│  │   async engine/session               │ │
│  └───────────────────────────────────────┘ │
└──────────────┬─────────────────────────────┘
               │ asyncpg
               ▼
      ┌────────────────────┐        ┌─────────────────────┐
      │     PostgreSQL      │        │   Groq API           │
      │ complaints,          │        │ llama-3.3-70b-       │
      │ draft_sessions       │        │ versatile             │
      └────────────────────┘        └─────────────────────┘
```

## Why domain-oriented, not layered

Backend folders are organized by **domain** (`complaints`, `drafts`, `ai`) rather than by
technical layer (`routers/`, `services/`, `repositories/`). Each domain owns its full
vertical slice — model through router — so a new feature touches one folder, not five
scattered ones, and two people working on different domains rarely collide on the same
files. `app/ai` is deliberately domain-agnostic (no DB access, no FastAPI dependency) so
it can be tested and reasoned about in isolation from the web/DB layers that call it.

## The central design decision: draft sessions are not complaints

The single most important structural choice in this system: **`draft_sessions` is a
separate table from `complaints`, not a status flag on the same table.**

The AI Co-Pilot operates on a draft that doesn't exist as a real record yet — the user
chats, the AI fills fields, the user corrects, the AI updates — and only
`POST /drafts/{id}/save` commits anything to `complaints`. This means:
- A half-finished or AI-hallucinated draft can never appear in complaint history,
  status reporting, or an audit trail.
- `save_as_complaint` enforces required fields at the one point that actually matters —
  the moment something becomes a real regulatory record — rather than validating a
  draft that's allowed to be incomplete at every intermediate step.
- Deleting a draft after save keeps the `draft_sessions` table small and makes its
  purpose unambiguous: working memory, not history.

## LangGraph agent design

One graph (`app/ai/log_complaint_graph.py`), two nodes:

```
START → extract_fields → assess_risk → END
```

- **`extract_fields`**: takes the new message/document text *and* the draft's existing
  fields as context, asks Groq (JSON mode) to extract only what's newly mentioned, and
  merges non-null results over what's already there. A field the message doesn't
  mention is left untouched — this single mechanism is what makes the same graph serve
  all three of "Log Complaint" (empty draft), "Edit Complaint" (correcting one field),
  and "Modify Extracted Data" (correcting after a document upload) without any
  conditional branching.
- **`assess_risk`**: takes the *merged* fields (not just the latest message) and
  produces severity/priority/next-action/reasoning — so a correction that changes the
  picture materially (e.g. adding "mold growth" to a particulate-matter complaint) can
  also revise the risk assessment.

Document extraction (Phase 6) and chat messages (Phase 4/5) both funnel into this same
graph via `DraftService._extract_and_apply` — a document upload is just a different
*source* of text, not a different tool.

Two of the assignment's bonus features live outside this graph on purpose:
**Completeness Checker** is a separate single-call LLM function (a judgment call about
prose quality, not a multi-step extraction pipeline); **Duplicate Detection** is
deliberately *not* LLM-based at all — an exact batch-number match is a deterministic
fact a SQL query answers correctly every time, and a regulated system shouldn't hand
that call to a probabilistic model. See
[docs/phase-8-bonus-ai-features.md](phase-8-bonus-ai-features.md) for the full reasoning.

## Database schema (simplified)

```
complaints                          draft_sessions
├── id (uuid, pk)                   ├── id (uuid, pk)
├── product_name                    ├── product_name (nullable)
├── batch_number                    ├── batch_number (nullable)
├── strength                        ├── strength (nullable)
├── customer_name                   ├── customer_name (nullable)
├── description                     ├── description (nullable)
├── affected_quantity                ├── affected_quantity (nullable)
├── severity (enum)                  ├── severity (enum, nullable)
├── status (enum)                    ├── priority (nullable)
├── priority (nullable)              ├── ai_suggested_next_action (nullable)
├── ai_suggested_next_action         ├── ai_reasoning (nullable)
├── ai_reasoning                     ├── chat_history (JSON list)
├── created_at / updated_at          └── created_at / updated_at
```

`severity` is one Postgres enum (`complaint_severity`) shared by both tables — see the
Alembic migration note in
[docs/phase-3-draft-sessions-and-copilot-ui.md](phase-3-draft-sessions-and-copilot-ui.md)
about `create_type=False` for why that needs a hand-adjusted migration.

## Frontend structure

```
src/
├── api/client.ts                    axios instance (no hardcoded Content-Type —
│                                     needed for multipart uploads to work)
├── app/store.ts, hooks.ts           Redux Toolkit store + typed hooks
└── features/
    ├── complaints/                  committed-record UI: list, detail, status workflow
    └── drafts/                      AI Co-Pilot UI: chat, form, risk card, insights panel
```

Two Redux slices (`complaints`, `draft`) mirror the two backend domains. The `draft`
slice holds exactly one active draft at a time — matching the actual UX (one complaint
being logged at a time via the co-pilot).

## Known limitations (stated honestly, not hidden)

- **`gemma2-9b-it` decommissioned.** The assignment's named Groq model no longer exists;
  switched to `llama-3.3-70b-versatile`, which the assignment itself lists as an
  alternative. See [phase-4 doc](phase-4-langgraph-log-complaint-tool.md).
- **Description replace-vs-append nuance.** When a follow-up message both corrects a
  field and adds genuinely new problem detail, the new description text replaces rather
  than appends to the prior one — a multi-message complaint build-up could lose earlier
  detail. See [phase-5 doc](phase-5-edit-complaint-tool.md).
- **No OCR.** Scanned-image PDFs correctly fail extraction with a clear error, per the
  assignment's explicit scope ("production-grade OCR... not required").
- **Status workflow enforces one rule** (closed is terminal), not strict linear
  ordering — a deliberate choice, not an oversight; see
  [phase-7 doc](phase-7-status-workflow.md).
- **No authentication** — explicitly scoped out; the assignment doesn't require it and
  the demo video doesn't show a login screen.
