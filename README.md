# AIVOA — AI-Powered Customer Complaint Management System

A Customer Complaint Management module for pharmaceutical (API/FDF) manufacturers, built
for the AIVOA Round 1 Full Stack Developer Assessment.

The core idea, straight from the reference demo video: a QA user never fills the
complaint form by hand. They describe the complaint in plain English — or upload a
complaint PDF/email — to an **AI Co-Pilot** panel, which extracts structured fields,
fills the form, and produces a risk assessment (severity, priority, next action,
reasoning). The user can then correct anything with another natural-language message,
and everything stays in sync, before saving the record.

## What's implemented

All four AI tools from the demo video, plus the full complaint lifecycle:

1. **Log Complaint** — natural language → structured form + risk assessment
2. **Edit Complaint** — natural language corrections that touch only what they mention
3. **Document Extraction** — upload a complaint PDF or email, same extraction pipeline
4. **Modify Extracted Data** — corrections after document upload, same mechanism as #2

Plus: complaint CRUD, list/detail views, a status workflow (New → Under Investigation →
Root Cause Identified → CAPA Assigned → Closed), and two bonus AI features
(**Completeness Checker**, **Duplicate Complaint Detection**).

Every phase below was built, tested (automated + manual, against the real Groq API and
real Postgres, not mocks), and documented before moving to the next — see
[`docs/`](docs/) for the full build log with what was actually verified at each step.

| Phase | What it delivers |
|---|---|
| 0 | Repo scaffold |
| 1 | Backend foundation — FastAPI + Postgres + Complaint CRUD |
| 2 | Frontend foundation — React + Redux, complaint list/create |
| 3 | Draft sessions + AI Co-Pilot chat panel UI |
| 4 | LangGraph: Log Complaint tool (NL → form + risk assessment) |
| 5 | LangGraph: Edit Complaint tool (NL partial updates) |
| 6 | Document extraction tool (PDF/email upload) |
| 7 | Modify extracted data tool + status workflow |
| 8 | Bonus AI features (Duplicate detection, Completeness checker) |
| 9 | Docker Compose (full stack in one command) |
| 10 | Final polish (this doc, architecture write-up) |

**Architecture, design decisions, and known limitations:** [docs/architecture.md](docs/architecture.md)

## Tech stack

- **Frontend:** React 19 + Redux Toolkit, Vite, self-hosted Google Inter font
- **Backend:** Python 3, FastAPI, async SQLAlchemy 2.0, Alembic
- **AI:** LangGraph, Groq — **`llama-3.3-70b-versatile`**, not the assignment's named
  `gemma2-9b-it`, which Groq has since decommissioned (confirmed live; see
  [docs/phase-4-langgraph-log-complaint-tool.md](docs/phase-4-langgraph-log-complaint-tool.md))
- **Database:** PostgreSQL 16
- **Infra:** Docker Compose

## Repo layout

```
complaint-system/
├── backend/         FastAPI service
│   ├── app/
│   │   ├── complaints/   committed QMS records: model, schemas, repo, service, router
│   │   ├── drafts/       AI-editable draft sessions + document extraction
│   │   ├── ai/           LangGraph graph, Groq client, prompts, completeness checker
│   │   ├── core/         config, logging, exceptions, health checks
│   │   └── shared/db/    Base, mixins, async engine/session
│   ├── alembic/          migrations
│   ├── tests/            37 automated tests
│   └── scripts/          sample-document generator
├── frontend/         React + Redux app
│   └── src/features/
│       ├── complaints/   list, detail, status workflow
│       └── drafts/       chat panel, form, risk card, insights panel
├── sample-data/      realistic sample complaint PDF + email for demoing document upload
└── docs/             one doc per phase (what was built, why, and what was verified) +
                       docs/architecture.md
```

## Quickstart

### Option A — Docker Compose (recommended, one command)

```bash
cd complaint-system
cp .env.example .env        # fill in your real GROQ_API_KEY
docker compose up --build
```
- Frontend: **http://localhost:8080**
- Backend / Swagger: **http://localhost:8000/docs**

Migrations run automatically on backend startup. See
[docs/phase-9-docker-compose.md](docs/phase-9-docker-compose.md) if Docker isn't already
installed on your machine.

### Option B — Manual (two terminals, for active development)

```bash
# Postgres (once)
brew install postgresql@16
brew services start postgresql@16
psql postgres -c "CREATE ROLE postgres WITH LOGIN SUPERUSER PASSWORD 'postgres';"
psql postgres -c "CREATE DATABASE aivoa OWNER postgres;"
```
```bash
# Terminal 1 — backend
cd complaint-system/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env         # fill in your real GROQ_API_KEY
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
```bash
# Terminal 2 — frontend
cd complaint-system/frontend
npm install
npm run dev
```
- Frontend: **http://localhost:5173**
- Backend / Swagger: **http://localhost:8000/docs**

## Testing

```bash
# Backend — 37 tests, all offline/mocked (no Postgres or Groq API needed to run these)
cd complaint-system/backend
source .venv/bin/activate
pytest -v

# Frontend — type-check
cd complaint-system/frontend
npx tsc -b
```

Every AI feature was also verified **manually against the real Groq API** at least once
per phase — see each phase doc in [`docs/`](docs/) for the exact `curl`/browser steps
used and what came back.

### Trying the AI tools yourself

1. Open the app, stay on **Log New Complaint**.
2. Type into the AI Co-Pilot: *"Apollo Pharmacy reported discolored capsules in
   amoxicillin capsules 500 mg"* — watch the form and risk assessment fill in.
3. Send a correction: *"Sorry, the batch number is BMX24602 and the affected quantity is
   48 capsules"* — only those two fields change.
4. Click **📎 Upload complaint PDF/email** and pick a file from
   [`sample-data/`](sample-data/) — same extraction, from a document instead of chat.
5. Click **🔍 Check completeness & duplicates** to see the bonus AI features.
6. **Save Complaint**, then open **All Complaints**, click the new row, and walk it
   through the status workflow.

## Environment variables

| Variable | Where | Purpose |
|---|---|---|
| `DATABASE_URL` | `backend/.env` | Async Postgres connection string |
| `GROQ_API_KEY` | `backend/.env` (and root `.env` for Docker Compose) | Your Groq API key — get one free at [console.groq.com](https://console.groq.com) |
| `GROQ_MODEL` | `backend/.env` | Defaults to `llama-3.3-70b-versatile` |
| `CORS_ORIGINS` | `backend/.env` | Comma-separated origins allowed to call the API |
| `VITE_API_BASE_URL` | `frontend/.env.local` (dev) or Docker build arg | Backend URL the frontend calls |

## What's out of scope (by design, not oversight)

- Authentication — assignment doesn't require it, demo video doesn't show it.
- Production-grade OCR — assignment explicitly says this isn't required; scanned-image
  PDFs fail extraction with a clear error instead of silently returning nothing.
- CAPA Recommendation, Complaint Summary, AI Risk Classification as standalone bonus
  features — risk classification is effectively covered by the Phase 4 risk-assessment
  node (severity/priority/reasoning); the other two were deprioritized in favor of
  Completeness Checker and Duplicate Detection.

Full reasoning behind every architectural decision, plus the honest list of known
limitations, is in [docs/architecture.md](docs/architecture.md).
