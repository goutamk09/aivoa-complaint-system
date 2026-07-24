# AIVOA — AI-Powered Customer Complaint Management System

A Customer Complaint Management module for pharmaceutical (API/FDF) manufacturers, built for the
AIVOA Round 1 Full Stack Developer Assessment.

The core idea: a QA user never fills the complaint form by hand. They describe the complaint in
plain English (or upload a complaint PDF/email) to an **AI Co-Pilot** panel, which extracts
structured fields, fills the form, and produces a risk assessment (severity, priority, next
action, reasoning). The user can then correct anything with another natural-language message
before saving the record.

## Status

This project is being built **phase by phase**, each one a working, demoable increment. See
[`docs/`](docs/) for a doc per phase and the full build log.

| Phase | What it delivers | Status |
|---|---|---|
| 0 | Repo scaffold | ✅ |
| 1 | Backend foundation — FastAPI + Postgres + Complaint CRUD | ✅ |
| 2 | Frontend foundation — React + Redux, complaint list/create | ✅ |
| 3 | Draft sessions + AI Co-Pilot chat panel UI | ✅ |
| 4 | LangGraph: Log Complaint tool (NL → form + risk assessment) | ✅ |
| 5 | LangGraph: Edit Complaint tool (NL partial updates) | ✅ |
| 6 | Document extraction tool (PDF/email upload) | ✅ |
| 7 | Modify extracted data tool + status workflow | ✅ |
| 8 | Bonus AI features (Duplicate detection, Completeness checker) | ✅ |
| 9 | Docker Compose (full stack in one command) | ✅ |
| 10 | Tests, docs polish | ⏳ |

## Tech stack

- **Frontend:** React + Redux Toolkit, Vite, Google Inter font
- **Backend:** Python 3, FastAPI, async SQLAlchemy, Alembic
- **AI:** LangGraph, Groq (`llama-3.3-70b-versatile` — the assignment's mandated
  `gemma2-9b-it` has since been decommissioned by Groq; see
  [docs/phase-4-langgraph-log-complaint-tool.md](docs/phase-4-langgraph-log-complaint-tool.md))
- **Database:** PostgreSQL
- **Infra:** Docker Compose (`docker compose up --build`)

## Repo layout

```
complaint-system/
├── backend/     FastAPI service, LangGraph agent, DB models/migrations
├── frontend/    React + Redux app (added in Phase 2)
└── docs/        One doc per phase + architecture notes
```

## Quickstart

Each phase's doc in [`docs/`](docs/) has exact run/test instructions for what exists at that
point. See [`docs/phase-1-backend-foundation.md`](docs/phase-1-backend-foundation.md) for the
current runnable state.
