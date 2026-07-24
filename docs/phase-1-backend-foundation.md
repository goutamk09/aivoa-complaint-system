# Phase 1 — Backend Foundation

## What we built

- FastAPI app (`backend/app/main.py`) with CORS, structured logging, and centralized
  exception handling.
- A domain-oriented backend layout: `app/core` (bootstrap concerns — config, logging,
  exceptions, health), `app/shared/db` (reusable DB infra — Base, mixins, session/engine),
  `app/complaints` (the one business domain so far: models → schemas → repository →
  service → router).
- Async SQLAlchemy 2.0 + `asyncpg` + Alembic, targeting PostgreSQL.
- The `Complaint` model — the persisted, committed QMS record — with fields for product,
  batch, customer, description, severity, status, priority, and two AI-output columns
  (`ai_suggested_next_action`, `ai_reasoning`) that stay `null` until Phase 4 wires up the
  LangGraph agent.
- Full CRUD API: `POST /complaints`, `GET /complaints` (with status filter + pagination),
  `GET /complaints/{id}`, `PATCH /complaints/{id}` (partial update — only sent fields
  change, everything else is preserved).
- Two health endpoints: `GET /health` (liveness — is the process up) and `GET /health/db`
  (readiness — can it reach Postgres), returning 502 via our own `ExternalServiceError`
  when the DB is down.
- 7 automated tests (`backend/tests/`) running against an in-memory SQLite DB via
  dependency-override, so `pytest` needs no running Postgres.

## Why these choices

- **Domain-oriented, not layered, folders.** A layered `routers/ services/ repositories/`
  split scales badly once there's more than one domain — every feature touches five
  scattered folders. `app/complaints/` keeping model→schema→repo→service→router together
  means Phase 3's `drafts` domain and Phase 6's `documents` domain can each get their own
  folder without touching this one.
- **Partial PATCH via `model_dump(exclude_unset=True)`.** The demo video's "Edit
  Complaint" AI tool corrects one field via natural language while leaving everything
  else untouched — the API needs to support that natively, not as an AI-specific special
  case. `test_partial_update_preserves_other_fields` proves it.
- **SQLite for tests, Postgres for real.** Using `sqlalchemy.Uuid` (the cross-dialect
  type) instead of the Postgres-specific UUID type is what makes this possible — tests
  run in milliseconds with zero external dependencies, while Alembic/prod still target
  real Postgres.
- **AI columns nullable from day one.** `ai_suggested_next_action` / `ai_reasoning` exist
  on the model now so Phase 4 doesn't need a second migration — but nothing populates
  them yet, which is an intentional, visible gap until Phase 4.

## How to run it

```bash
# 1. Postgres must be running and the aivoa DB must exist (already done for you if
#    you're continuing this exact environment; otherwise:)
brew services start postgresql@16
psql postgres -c "CREATE ROLE postgres WITH LOGIN SUPERUSER PASSWORD 'postgres';"
psql postgres -c "CREATE DATABASE aivoa OWNER postgres;"

# 2. Backend setup
cd complaint-system/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then edit .env — DATABASE_URL and GROQ_API_KEY

# 3. Apply migrations
alembic upgrade head

# 4. Run the server
uvicorn app.main:app --reload --port 8000
```

Interactive API docs: http://localhost:8000/docs

## How to test it

**Automated tests** (no Postgres needed — uses in-memory SQLite):

```bash
cd complaint-system/backend
source .venv/bin/activate
pytest -v
```
Expect: `7 passed`.

**Manual smoke test against real Postgres** (server running from step 4 above):

```bash
curl http://localhost:8000/health
curl http://localhost:8000/health/db

curl -X POST http://localhost:8000/complaints -H "Content-Type: application/json" -d '{
  "product_name": "Amoxicillin Capsules 500mg",
  "batch_number": "BMX24601",
  "customer_name": "Apollo Pharmacy",
  "description": "Discolored capsules reported in the batch.",
  "affected_quantity": "24 capsules",
  "severity": "major"
}'
# copy the returned "id", then:
curl http://localhost:8000/complaints
curl http://localhost:8000/complaints/<id>
curl -X PATCH http://localhost:8000/complaints/<id> -H "Content-Type: application/json" \
  -d '{"batch_number": "BMX24602", "affected_quantity": "48 capsules"}'
# confirm product_name/customer_name/description are unchanged in the response
```

**Verify migrations against the real DB:**

```bash
psql postgresql://postgres:postgres@localhost:5432/aivoa -c '\dt'
alembic current      # should show the one revision, marked (head)
alembic history
```

All of the above was run and verified in this environment before this phase was marked
done — see the summary at the end of this doc for exact output.

## Verified in this session

- `alembic upgrade head` created `complaints` and `alembic_version` tables in a real,
  locally-installed Postgres 16 instance.
- Full CRUD flow (`POST` → `GET list` → `GET by id` → `PATCH`) exercised via `curl`
  against the running server and real Postgres — partial `PATCH` confirmed to leave
  untouched fields intact.
- `pytest -v` → 7/7 passed.
