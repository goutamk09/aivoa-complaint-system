# Phase 2 — Frontend Foundation

## What we built

- Vite + React 19 + TypeScript app in `frontend/`, self-hosted Google **Inter** font via
  `@fontsource/inter` (no external font CDN request at runtime).
- Redux Toolkit store (`src/app/store.ts`) with one slice so far: `complaintsSlice`
  (`src/features/complaints/complaintsSlice.ts`), using `createAsyncThunk` for
  `fetchComplaints`, `createComplaint`, `updateComplaint` against the Phase 1 API.
- A typed Axios client (`src/api/client.ts`) reading the API base URL from
  `VITE_API_BASE_URL`.
- Two components: `ComplaintForm` (manual create form — every field from the backend's
  `ComplaintCreate` schema) and `ComplaintList` (table view, fetched on mount, severity
  shown as a colored badge).
- Global stylesheet (`src/styles/global.css`) — a plain two-panel layout: form on the
  left, list on the right, matching the reference screenshot's structure ahead of Phase
  3 replacing the left panel's *interaction model* (not its position).

## Why these choices

- **Manual form now, on purpose.** The demo video's actual UX has the AI chat panel
  filling this form — but Phase 2's job is proving the CRUD wiring end-to-end
  (Redux → Axios → FastAPI → Postgres) before we add an LLM in the loop. The form's own
  hint text (`"Phase 3 replaces this with the AI Co-Pilot chat panel"`) says this
  honestly instead of pretending this is final UX.
- **Redux Toolkit over plain `useState`/Context.** Complaint data needs to be shared
  between the list and, from Phase 3 on, a draft-session chat panel that's editing the
  same in-flight record — a single global slice avoids prop-drilling that state through
  unrelated components.
- **`@fontsource/inter` over a Google Fonts `<link>` tag.** Self-hosting means the font
  is bundled at build time — no external network dependency, no CSP exception needed,
  and no layout shift waiting on a third-party request.

## How to run it

```bash
# Terminal 1 — backend (see docs/phase-1-backend-foundation.md if not already running)
cd complaint-system/backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend
cd complaint-system/frontend
npm install     # first time only
npm run dev
```

Open **http://localhost:5173**. If your backend isn't on port 8000, copy
`frontend/.env.example` to `frontend/.env.local` and set `VITE_API_BASE_URL`.

## How to test it

**Type-check:**
```bash
cd complaint-system/frontend
npx tsc -b
```
Expect: no output (clean).

**Manual verification** (already performed in this session, in a real browser):
1. Loaded `http://localhost:5173` — form on the left, complaint table on the right,
   populated with the complaints created via `curl` in Phase 1.
2. Filled every field of the form (`Metformin Hydrochloride Tablets 500mg`,
   `CHG260712A`, `Kanto Distributors`, severity `Major`, a description) and clicked
   **Save Complaint**.
3. Confirmed: the new complaint appeared at the top of the table immediately, the form
   reset to empty, and the row persisted in Postgres (verified via `psql`).

This proves the full Redux → Axios → FastAPI → SQLAlchemy → Postgres round trip works,
which is the exact pipe Phase 4's AI tool will populate programmatically instead of by
hand.

## Verified in this session

- `npx tsc -b` — clean, no type errors.
- Both dev servers started; full create-and-list flow exercised in a real Chromium
  browser via screenshots, not just assumed from code.
