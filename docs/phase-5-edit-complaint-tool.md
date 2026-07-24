# Phase 5 — Edit Complaint Tool (NL Partial Field Corrections)

## What we built

This phase is a fix, not new infrastructure — Phase 4 already built one LangGraph graph
that both "Log Complaint" and "Edit Complaint" (the demo video's two separate AI tools)
share, because a correction message and an initial description are the same operation:
extract whatever fields are mentioned, merge over what's already there. What Phase 4
didn't get right was `description` — it was regenerated from every message, including
pure corrections, silently overwriting the original complaint text.

**The fix, in `backend/app/ai/`:**
- `prompts.py` — `EXTRACTION_SYSTEM_PROMPT` now explicitly instructs the model:
  `description` should only get a new value if the *new* message actually describes the
  nature of the defect. A message that's purely a correction to batch
  number/quantity/dates/names must return `description: null` so the merge logic
  (already correct since Phase 4) leaves the existing value alone.
- `log_complaint_graph.py` — `extract_fields_node` now passes the draft's existing
  fields as context to the extraction call (`"Fields captured so far (JSON): ..."`), so
  the model has the information it needs to tell "this is a correction" from "this
  restates the problem."
- 2 new tests, including a named regression test
  (`test_correction_message_does_not_overwrite_existing_description`) tied directly to
  the bug this phase fixes.

## Why this approach, not a separate "Edit" endpoint

The demo video presents Log Complaint and Edit Complaint as two different tools, but
they're the same underlying operation at the data level: *given a message and the
current draft state, extract what's mentioned and merge it in.* Building a second
endpoint or a second LangGraph graph for "edit" would duplicate the extraction prompt,
the risk-assessment call, and the merge logic for no behavioral difference — the only
thing that actually needed to change was making the *existing* graph aware of prior
state so it can reason about what's a correction. One graph, one endpoint
(`POST /drafts/{id}/messages`), used twice in the demo flow.

## Verified live against the real Groq API (this session)

Reproduced the exact demo video sequence in the browser:
1. Sent `"Apollo Pharmacy reported discolored capsules in amoxicillin capsules 500 mg"`
   → form populated: product, strength, customer, `description: "discolored capsules"`,
   severity `major`.
2. Sent the correction: `"Sorry, the batch number is BMX24602 and the affected quantity
   is 48 capsules"` → batch number and affected quantity updated; **description remained
   "discolored capsules"**, unchanged — confirmed via screenshot.

Also tested the boundary case: a follow-up message that *does* introduce new problem
information (e.g. mentioning mold growth in addition to the original particulate-matter
complaint) correctly updates `description` and even escalates `severity` to `critical`.
One nuance worth flagging honestly: in that case the new description text currently
*replaces* rather than *combines with* the prior description, so a multi-issue complaint
built up over several messages could lose earlier detail. Documented here rather than
silently accepted — a reasonable Phase 8+/bonus refinement (e.g. asking the model to
append rather than replace when both an old and new issue are present), not blocking for
this assessment's scope.

## How to run / test it

Same servers as Phase 4 — no new setup.

**Automated:**
```bash
cd complaint-system/backend
source .venv/bin/activate
pytest -v     # 21 passed
```

**Manual, against the real API** (the exact sequence run this session):
```bash
DRAFT_ID=$(curl -s -X POST http://localhost:8000/drafts | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")

curl -s -X POST http://localhost:8000/drafts/$DRAFT_ID/messages -H "Content-Type: application/json" \
  -d '{"content": "Apollo Pharmacy reported discolored capsules in amoxicillin capsules 500 mg"}' \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['description'])"
# -> discolored capsules

curl -s -X POST http://localhost:8000/drafts/$DRAFT_ID/messages -H "Content-Type: application/json" \
  -d '{"content": "Sorry, the batch number is BMX24602 and the affected quantity is 48 capsules"}' \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['description'], d['batch_number'], d['affected_quantity'])"
# -> discolored capsules BMX24602 48 capsules   (description unchanged, others updated)
```

## Verified in this session

- `pytest -v` → 21/21 passed, including the new regression test.
- Live Groq API + real browser walkthrough of the exact demo video correction scenario —
  screenshot confirms `description` survives the correction unchanged.
- Boundary-tested a message that legitimately adds new problem detail; documented the
  one remaining nuance (replace vs. append) rather than treating it as fully solved.
