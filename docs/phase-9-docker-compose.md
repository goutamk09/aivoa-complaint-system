# Phase 9 — Docker Compose (Full Stack)

## What we built

- `backend/Dockerfile` — `python:3.12-slim`, installs `requirements.txt`, and on
  container start runs `alembic upgrade head` before `uvicorn` — migrations apply
  automatically, no separate migration job to orchestrate for this assessment's scope.
- `frontend/Dockerfile` — multi-stage: `node:22-slim` builds the Vite production bundle
  (`VITE_API_BASE_URL` baked in at build time via an `ARG`, defaulting to
  `http://localhost:8000` since it's the *browser*, not the frontend container, that
  calls the API), then `nginx:alpine` serves the static files with an SPA fallback
  (`nginx.conf`).
- `docker-compose.yml` at the repo root: three services — `postgres` (with a
  healthcheck), `backend` (waits for Postgres to be healthy, has its own healthcheck),
  `frontend` (waits for backend). Named volume for Postgres data so it survives
  `docker compose down` (not `down -v`).
- Root `.env.example` / `.env` for `GROQ_API_KEY` — Docker Compose reads a root `.env`
  automatically for `${VAR}` substitution in `docker-compose.yml`.

## A real environment gap, and how it was resolved

This machine had no Docker installed at all — not Docker Desktop, not any CLI runtime.
Rather than write untested YAML and hope, I installed **Colima** (a lightweight,
CLI-only container runtime — `brew install colima docker docker-compose`) specifically
so this phase could be genuinely verified end-to-end, the same standard as every other
phase in this build. This was a deliberate choice to confirm with you first, since it's
a real, if easily reversible, change to your machine (a new background VM).

## Verified live, this session

```
docker compose build   # both images built successfully
docker compose up -d   # all three containers started
```
- `postgres` reported `healthy`.
- `backend` reported `healthy`; `curl http://localhost:8000/health` and `/health/db`
  both returned `200`. Alembic ran automatically inside the container — confirmed via
  `docker compose exec postgres psql -U postgres -d aivoa -c '\dt'` showing
  `complaints`, `draft_sessions`, and `alembic_version` all present, created without any
  manual migration step.
- `frontend` served the app at `http://localhost:8080` — confirmed with a real browser
  screenshot.
- **Full real-AI round trip through the containerized stack**: opened
  `http://localhost:8080`, sent "Apollo Pharmacy reported discolored capsules in
  amoxicillin capsules 500 mg" to the AI Co-Pilot, and got back a genuine Groq
  extraction + risk assessment (Major severity, priority 2, correct reasoning) —
  screenshot confirms it, and a follow-up `psql` query confirmed the draft was actually
  persisted in the containerized Postgres.
- Tore the stack down cleanly with `docker compose down` afterward.

## How to run it yourself

```bash
cd complaint-system
cp .env.example .env   # fill in your real GROQ_API_KEY
docker compose up --build
```

- Frontend: **http://localhost:8080**
- Backend/Swagger: **http://localhost:8000/docs**
- Postgres: `localhost:5432` (user/pass/db: `postgres`/`postgres`/`aivoa`)

```bash
docker compose down          # stop, keep data
docker compose down -v       # stop and wipe the Postgres volume
```

## Verified in this session

- `docker compose build` — both images built cleanly.
- `docker compose up -d` — all three containers started and reported healthy.
- Real Groq API round trip exercised through the fully containerized stack, in a real
  browser, with data confirmed persisted in the containerized Postgres via `psql`.
- Clean teardown via `docker compose down`.
