import pytest

from app.ai import log_complaint_graph


async def test_run_log_complaint_graph_merges_new_fields_over_existing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    call_count = {"n": 0}

    async def fake_complete_json(system_prompt: str, user_prompt: str) -> dict:
        call_count["n"] += 1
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
