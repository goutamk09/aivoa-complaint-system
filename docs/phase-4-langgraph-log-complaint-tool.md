# Phase 4 — LangGraph Agent: Log Complaint Tool

## What we built

- New `app/ai/` module:
  - `groq_client.py` — thin async wrapper around the Groq SDK's
    `chat.completions.create`, using JSON mode (`response_format={"type": "json_object"}`)
    so the LLM's output parses as structured data, not free text. Any failure (network,
    bad key, invalid JSON back) raises our own `ExternalServiceError`.
  - `prompts.py` — the two system prompts: field extraction and risk assessment, each
    specifying an exact JSON schema and pharma-specific guidance (e.g. what counts as
    "critical" vs. "major").
  - `log_complaint_graph.py` — a real **LangGraph** `StateGraph` with two nodes:
    `extract_fields` → `assess_risk`, wired `START → extract_fields → assess_risk → END`.
- `DraftService.send_message` (Phase 3's stub) now calls this graph for real: extracts
  structured fields from the message, merges them over the draft's existing fields
  (a field the message doesn't mention is left untouched), runs risk assessment on the
  merged result, and writes a human-readable summary back into the chat as the
  assistant's reply.
- Graceful degradation: if the Groq call fails for any reason, the user's message is
  still saved and the assistant replies with an apology instead of the whole request
  502ing — the chat stays usable even when the AI layer is down.
- 7 new tests (20 total): the field/risk extraction merge logic (mocked at the
  `complete_json` boundary, no network), the Groq client's error handling (mocked HTTP
  client), and `DraftService.send_message`'s behavior including the failure path.

## An important correction from the assignment brief

The assignment names `gemma2-9b-it` as the required Groq model. **That model has since
been decommissioned** — I confirmed this by hitting `GET /openai/v1/models` on Groq's
API and by getting a live `400 model_decommissioned` error from a real chat completion
call in this session (see the raw error in git history / terminal output if needed).
Groq's currently active models (checked live) include `llama-3.3-70b-versatile`, which
the assignment itself explicitly lists as an acceptable alternative ("You may also
consider llama-3.3-70b-versatile for context"). `GROQ_MODEL` now defaults to that model
in `.env`, `.env.example`, and `Settings`. This is worth saying out loud in the demo
video and interview — it's a real, current fact about the assignment's own spec, not a
choice we made for convenience.

## Why these choices

- **Two graph nodes, not one.** Extraction and risk assessment are genuinely different
  reasoning tasks with different prompts and different failure modes — keeping them as
  separate LangGraph nodes means either one can be tested, retried, or swapped
  independently (e.g. Phase 8's bonus features can add a `duplicate_check` node in
  parallel with `assess_risk` without touching extraction).
- **JSON mode + strict schema in the prompt, not output parsing/regex.** LLMs are
  unreliable at producing exactly the shape you want from free text; JSON mode
  guarantees syntactic validity, and the prompt's explicit key list + null-if-unsure rule
  is what keeps the *semantics* honest (the model is told not to invent values).
- **Merge-over-existing, not replace-wholesale.** `extract_fields_node` only overwrites a
  field if the LLM actually returned a non-null value for it. This is what makes the same
  graph serve both "Log Complaint" (empty draft, everything gets filled) and the
  correction scenario from the demo ("sorry, the batch number is X") without any special
  casing — proven directly against the real API in this session (see below).
- **Fail soft, not loud.** An LLM call is a dependency on someone else's infrastructure;
  treating its failure as a request-ending 502 would make the whole complaint-logging
  flow fragile. Catching `ExternalServiceError` inside `send_message` and replying with a
  plain-language apology (still logging the user's message) keeps the human able to fall
  back to manual entry, per NFR2 (AI output is assistive, never load-bearing for the
  system staying usable).

## Known limitation (flagging honestly, to fix in Phase 5)

Tested live against the real API: sending a correction message ("Sorry, the batch number
is BMX24602 and the affected quantity is 48 capsules") correctly preserved
`product_name`, `customer_name`, and `strength` — but it **also regenerated
`description`** from the correction message alone, overwriting the original complaint
description. This happens because the extraction prompt asks for a fresh `description`
every turn rather than treating it as "only update if this message is actually
describing the defect." Phase 5 (Edit Complaint) needs to fix this — likely by having the
extraction node only overwrite `description` when the new message plausibly describes a
new/different issue, not on every field-only correction.

## How to run it

No new setup beyond Phase 1-3 — same servers, same migrations. Just make sure
`backend/.env` has a real `GROQ_API_KEY` and `GROQ_MODEL=llama-3.3-70b-versatile`.

```bash
cd complaint-system/backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```
```bash
cd complaint-system/frontend
npm run dev
```

## How to test it

**Automated** (all mocked — no real API calls, no cost, deterministic):
```bash
cd complaint-system/backend
source .venv/bin/activate
pytest -v     # 20 passed
```

**Manual, against the real Groq API** (exactly what was run and verified this session):
```bash
DRAFT_ID=$(curl -s -X POST http://localhost:8000/drafts | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")

curl -s -X POST http://localhost:8000/drafts/$DRAFT_ID/messages -H "Content-Type: application/json" \
  -d '{"content": "Apollo Pharmacy reported discolored capsules in amoxicillin capsules 500 mg"}' | python3 -m json.tool
# -> product_name, strength, customer_name, description, severity=major, priority,
#    next_action, and reasoning all populated by the real model in ~1-2 seconds

curl -s -X POST http://localhost:8000/drafts/$DRAFT_ID/messages -H "Content-Type: application/json" \
  -d '{"content": "Sorry, the batch number is BMX24602 and the affected quantity is 48 capsules"}' | python3 -m json.tool
# -> batch_number and affected_quantity update; product_name/customer_name/strength
#    are preserved (description is NOT — see Known Limitation above)
```

**Browser** (also done this session): opened the "Log New Complaint" tab, typed a
complaint into the AI Co-Pilot, hit Send, and watched the left form and the risk
assessment card populate live from the real Groq response — no manual typing.

## Verified in this session

- Confirmed `gemma2-9b-it` is decommissioned (live 400 from Groq) and switched to
  `llama-3.3-70b-versatile` (confirmed live and working).
- Full Log Complaint flow exercised against the real Groq API via `curl` and in a real
  browser — form + risk assessment populated correctly from natural language.
- Correction/edit scenario exercised against the real API — confirmed field preservation
  works, and documented the one field (`description`) that doesn't yet behave correctly.
- `pytest -v` → 20/20 passed, all offline/mocked.
