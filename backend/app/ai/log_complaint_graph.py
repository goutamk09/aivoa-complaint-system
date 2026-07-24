import json
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.ai import prompts
from app.ai.groq_client import complete_json

EXTRACTABLE_FIELDS = (
    "product_name",
    "batch_number",
    "strength",
    "customer_name",
    "description",
    "affected_quantity",
)


class LogComplaintState(TypedDict):
    message: str
    existing_fields: dict
    merged_fields: dict
    risk: dict


async def extract_fields_node(state: LogComplaintState) -> LogComplaintState:
    """Node 1: pull structured fields out of the user's natural-language message and
    merge them over whatever the draft already had. A field the message doesn't mention
    comes back null from the LLM and is left untouched here — this is what makes the
    same graph usable for both "Log Complaint" (empty draft) and "Edit Complaint"
    (correcting one field of an existing draft) without any branching logic.
    """
    existing_json = json.dumps(state["existing_fields"])
    user_prompt = f"Fields captured so far (JSON): {existing_json}\n\nNew message: {state['message']}"
    raw = await complete_json(prompts.EXTRACTION_SYSTEM_PROMPT, user_prompt)

    merged = dict(state["existing_fields"])
    for field in EXTRACTABLE_FIELDS:
        value = raw.get(field)
        if value:
            merged[field] = value

    return {**state, "merged_fields": merged}


async def assess_risk_node(state: LogComplaintState) -> LogComplaintState:
    """Node 2: given the merged fields (not just this one message), produce a risk
    assessment. Runs after extraction so a correction (e.g. batch number changes) can
    also revise the assessment if it materially changes the picture.
    """
    fields_json = json.dumps(state["merged_fields"])
    user_prompt = f"Known complaint fields (JSON): {fields_json}\n\nOriginal message: {state['message']}"
    raw = await complete_json(prompts.RISK_ASSESSMENT_SYSTEM_PROMPT, user_prompt)

    risk = {
        "severity": raw.get("severity", "minor"),
        "priority": raw.get("priority"),
        "next_action": raw.get("next_action"),
        "reasoning": raw.get("reasoning"),
    }
    return {**state, "risk": risk}


def _build_graph():
    builder = StateGraph(LogComplaintState)
    builder.add_node("extract_fields", extract_fields_node)
    builder.add_node("assess_risk", assess_risk_node)
    builder.add_edge(START, "extract_fields")
    builder.add_edge("extract_fields", "assess_risk")
    builder.add_edge("assess_risk", END)
    return builder.compile()


# Compiled once at import time — a LangGraph graph is immutable/stateless once built,
# only the per-invocation `state` dict changes across calls.
_graph = _build_graph()


async def run_log_complaint_graph(message: str, existing_fields: dict) -> dict:
    result = await _graph.ainvoke(
        {"message": message, "existing_fields": existing_fields, "merged_fields": {}, "risk": {}}
    )
    return {"fields": result["merged_fields"], "risk": result["risk"]}
