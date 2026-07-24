import pytest

from app.ai import log_complaint_graph


async def test_run_log_complaint_graph_merges_new_fields_over_existing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    call_count = {"n": 0}
    captured_prompts = []

    async def fake_complete_json(system_prompt: str, user_prompt: str) -> dict:
        call_count["n"] += 1
        captured_prompts.append(user_prompt)
        if call_count["n"] == 1:  # extraction call
            return {
                "product_name": None,  # not mentioned this turn -> must not clobber existing
                "batch_number": "BMX24602",
                "strength": None,
                "customer_name": None,
                "description": None,
                "affected_quantity": "48 capsules",
            }
        return {  # risk assessment call
            "severity": "major",
            "priority": 2,
            "next_action": "Route to QA investigation",
            "reasoning": "Batch-specific defect reported.",
        }

    monkeypatch.setattr(log_complaint_graph, "complete_json", fake_complete_json)

    existing = {
        "product_name": "Amoxicillin Capsules 500mg",
        "batch_number": "BMX24601",
        "strength": None,
        "customer_name": "Apollo Pharmacy",
        "description": "Discolored capsules reported.",
        "affected_quantity": None,
    }

    result = await log_complaint_graph.run_log_complaint_graph(
        "Sorry, the batch number is BMX24602 and the affected quantity is 48 capsules",
        existing,
    )

    fields = result["fields"]
    assert fields["batch_number"] == "BMX24602"  # updated
    assert fields["affected_quantity"] == "48 capsules"  # updated
    assert fields["product_name"] == "Amoxicillin Capsules 500mg"  # preserved
    assert fields["customer_name"] == "Apollo Pharmacy"  # preserved
    assert fields["description"] == "Discolored capsules reported."  # preserved

    assert result["risk"]["severity"] == "major"
    assert result["risk"]["priority"] == 2
    assert call_count["n"] == 2  # both graph nodes ran

    # The extraction call must actually receive the existing fields as context (Phase 5
    # fix) — without this, the model has no basis for judging whether a message is "just
    # a correction" vs. a genuinely new description.
    assert "Discolored capsules reported." in captured_prompts[0]
    assert "Fields captured so far" in captured_prompts[0]


async def test_correction_message_does_not_overwrite_existing_description(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Regression test for the Phase 4 bug: a pure field-correction message (no new
    problem description) must leave `description` untouched, matching the demo video's
    'Edit Complaint' scenario exactly."""

    async def fake_complete_json(system_prompt: str, user_prompt: str) -> dict:
        if "extraction" in system_prompt.lower() or "Batch" in user_prompt:
            return {
                "product_name": None,
                "batch_number": "BMX24602",
                "strength": None,
                "customer_name": None,
                "description": None,  # correctly withheld per the updated prompt rule
                "affected_quantity": "48 capsules",
            }
        return {"severity": "major", "priority": 2, "next_action": "x", "reasoning": "x"}

    monkeypatch.setattr(log_complaint_graph, "complete_json", fake_complete_json)

    existing = {
        "product_name": "Amoxicillin Capsules 500mg",
        "batch_number": "BMX24601",
        "strength": None,
        "customer_name": "Apollo Pharmacy",
        "description": "Discolored capsules reported.",
        "affected_quantity": None,
    }

    result = await log_complaint_graph.run_log_complaint_graph(
        "Sorry, the batch number is BMX24602 and the affected quantity is 48 capsules",
        existing,
    )

    assert result["fields"]["description"] == "Discolored capsules reported."
