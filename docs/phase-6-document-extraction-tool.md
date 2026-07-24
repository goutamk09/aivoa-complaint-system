# Phase 6 — Document Extraction Tool (PDF/Email Upload)

## What we built

- `backend/app/drafts/document_extraction.py` — turns an uploaded file into raw text:
  - **PDF** via `pypdf` (text-based PDFs only — per the assignment, "production-grade
    OCR or document parsing is not required," so scanned-image PDFs correctly raise a
    clear `ValidationFailedError` instead of silently returning nothing).
  - **`.eml`** via Python's built-in `email` module — walks multipart messages for the
    `text/plain` part, and prepends `Subject`/`From` headers as context.
  - **`.txt`** — decoded directly.
  - Anything else → `ValidationFailedError` (422), naming the file and what's supported.
- `POST /drafts/{id}/documents` (multipart upload) in `app/drafts/router.py`.
- `DraftService`: refactored the Phase 4/5 extraction logic out of `send_message` into a
  shared `_extract_and_apply(draft, source_text, chat_user_label)`. Both `send_message`
  (chat) and the new `process_document` (upload) call the exact same LangGraph
  extraction + risk-assessment pipeline — a document upload is just a different *source*
  of text, not a different tool. The chat history logs an upload marker
  (`📎 Uploaded document: filename.pdf`) rather than dumping the full extracted text into
  the visible conversation.
- Frontend: a "📎 Upload complaint PDF/email" button in `ChatPanel`, wired to a new
  `uploadDocument` thunk in `draftSlice` (multipart `FormData`, using axios's automatic
  boundary handling — `apiClient`'s hardcoded `Content-Type: application/json` default
  had to be removed for this to work, since it would otherwise override the multipart
  header on every request, not just this one).
- `backend/scripts/generate_sample_documents.py` + `sample-data/` — a text-based PDF
  (`sample-complaint-kanto-distributors.pdf`, a Metformin API contamination complaint)
  and a plain-text `.eml` (`sample-complaint-apollo-pharmacy.eml`, an Amoxicillin
  discoloration complaint) for demoing this tool, per the assignment's note that you may
  create your own realistic sample documents.
- 6 new tests (27 total): text extraction from `.txt`/`.eml`, rejection of unsupported
  types and blank-text PDFs, and the full upload → extraction → draft-update flow.

## Why reuse the graph instead of building a separate pipeline

Extraction from a chat message and extraction from a parsed document are the same
operation once you have raw text — "here is some text describing a complaint, pull out
the structured fields and assess risk." Building a second graph or a parallel code path
for documents would mean two prompts to maintain and two places a future field could go
out of sync. The only genuinely different concerns are (1) getting text *out of* a
PDF/email in the first place, which is `document_extraction.py`'s only job, and (2) what
shows up in the chat transcript, which is just the `chat_user_label` parameter.

## Verified live, against the real Groq API (this session)

1. Extracted real text from the generated PDF via `pypdf` directly (no server) — every
   field (product, lot number, quantity, description) came through correctly.
2. Uploaded that PDF to a running server via `curl -F` → Groq correctly extracted
   `product_name`, `batch_number`, `customer_name`, `description`, `affected_quantity`,
   **and classified it `critical` severity / priority 1** (foreign particulate matter in
   an API lot is a patient-safety-relevant defect — the risk prompt's guidance held up).
3. Sent a correction message after the PDF upload (exactly the demo video's Step 4:
   "Sorry, the batch number is..., and affected quantity is...") — batch number and
   quantity updated, `description`/`product_name`/`customer_name` stayed intact (the
   Phase 5 fix holds for post-extraction corrections too, not just chat-originated
   drafts).
4. Uploaded the `.eml` sample → correctly extracted product, batch, and customer from
   the email body, classified `major` severity.
5. Confirmed a `.docx` upload is rejected with a clear 422 (`"Unsupported file type"`).
6. Frontend: type-checks clean (`tsc -b`), upload button renders and is wired to the
   `uploadDocument` thunk — actual file-picker interaction wasn't drivable by this
   session's browser automation (no OS file-dialog access from the sandboxed pane), so
   I verified the underlying mechanism end-to-end via the API instead. Worth clicking
   through it yourself once to see the real file picker.

## How to run / test it

Same servers, no new setup.

**Automated:**
```bash
cd complaint-system/backend
source .venv/bin/activate
pytest -v     # 27 passed
```

**Manual, against the real API:**
```bash
DRAFT_ID=$(curl -s -X POST http://localhost:8000/drafts | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")

curl -s -X POST http://localhost:8000/drafts/$DRAFT_ID/documents \
  -F "file=@sample-data/sample-complaint-kanto-distributors.pdf;type=application/pdf" \
  | python3 -m json.tool

curl -s -X POST http://localhost:8000/drafts/$DRAFT_ID/documents \
  -F "file=@sample-data/sample-complaint-apollo-pharmacy.eml;type=message/rfc822" \
  | python3 -m json.tool
```

**Browser:** open "Log New Complaint", click "📎 Upload complaint PDF/email", pick either
file in `sample-data/` — the form and risk assessment should populate exactly like a
chat message would.

## Verified in this session

- `pytest -v` → 27/27 passed.
- `tsc -b` → clean.
- Real PDF and real `.eml` both extracted correctly against the live Groq API, including
  a correction message applied after document extraction (Phase 5's fix confirmed to
  hold in this new path too).
- Confirmed the unsupported-file-type rejection path returns a clear 422.
