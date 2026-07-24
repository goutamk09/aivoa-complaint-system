import json

from app.ai.groq_client import complete_json

COMPLETENESS_SYSTEM_PROMPT = """\
You are a QA reviewer for a pharmaceutical Customer Complaint Management system, \
checking whether a complaint record has enough information to begin a real \
investigation — not just whether form fields are non-empty, but whether the content is \
actually useful for root cause analysis.

Respond with strict JSON, exactly these keys, no others:
{
  "score": integer from 0 (unusable) to 100 (fully investigation-ready),
  "missing_items": array of short strings — specific things a QA investigator would \
still want to know (e.g. "exact date the defect was first noticed", "whether other \
batches from the same line were affected", "photographic evidence of the defect"),
  "notes": string — 1-2 sentences of overall assessment
}

Guidance:
- A record with all form fields technically filled can still score low if the \
description is vague (e.g. "there's a problem with the tablets" tells you nothing \
actionable).
- missing_items should be genuinely useful follow-up questions, not a restatement of \
which form fields are blank — that's already enforced separately by the form itself.
- If the record already looks investigation-ready, return an empty missing_items list \
and a high score.
"""


async def check_completeness(fields: dict) -> dict:
    fields_json = json.dumps(fields)
    raw = await complete_json(COMPLETENESS_SYSTEM_PROMPT, f"Complaint fields (JSON): {fields_json}")
    return {
        "score": raw.get("score", 0),
        "missing_items": raw.get("missing_items", []),
        "notes": raw.get("notes", ""),
    }
