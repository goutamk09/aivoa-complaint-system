import pytest
from httpx import AsyncClient

from app.core.exceptions import ExternalServiceError


async def _create_draft(client: AsyncClient) -> str:
    response = await client.post("/drafts")
    assert response.status_code == 201
    return response.json()["id"]


@pytest.fixture(autouse=True)
def _mock_langgraph(monkeypatch: pytest.MonkeyPatch):
    """Tests must never make real Groq API calls (slow, costs money, flaky offline) —
    patch the graph entry point at the one place DraftService calls it. Real end-to-end
    verification against the live Groq API is done manually (see
    docs/phase-4-langgraph-log-complaint-tool.md), not in the automated suite.
    """

    async def fake_run_log_complaint_graph(message: str, existing_fields: dict) -> dict:
        fields = dict(existing_fields)
        if "discolored" in message.lower() or "discoloration" in message.lower():
            fields["product_name"] = fields.get("product_name") or "Amoxicillin Capsules 500mg"
            fields["description"] = "Discolored capsules reported."
        return {
            "fields": fields,
            "risk": {
                "severity": "major",
                "priority": 2,
                "next_action": "Route to QA investigation",
                "reasoning": "Discoloration indicates a possible quality defect.",
            },
        }

    monkeypatch.setattr(
        "app.drafts.service.run_log_complaint_graph", fake_run_log_complaint_graph
    )
    return fake_run_log_complaint_graph


async def test_create_draft_starts_empty(client: AsyncClient) -> None:
    response = await client.post("/drafts")
    assert response.status_code == 201
    body = response.json()
    assert body["product_name"] is None
    assert body["chat_history"] == []


async def test_send_message_appends_to_chat_history(client: AsyncClient) -> None:
    draft_id = await _create_draft(client)

    response = await client.post(
        f"/drafts/{draft_id}/messages",
        json={"content": "Apollo Pharmacy reported discolored capsules"},
    )

    assert response.status_code == 200
    body = response.json()
    history = body["chat_history"]
    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "Apollo Pharmacy reported discolored capsules"
    assert history[1]["role"] == "assistant"


async def test_send_message_extracts_fields_and_risk_assessment(client: AsyncClient) -> None:
    draft_id = await _create_draft(client)

    response = await client.post(
        f"/drafts/{draft_id}/messages",
        json={"content": "Apollo Pharmacy reported discolored capsules"},
    )

    body = response.json()
    assert body["product_name"] == "Amoxicillin Capsules 500mg"
    assert body["description"] == "Discolored capsules reported."
    assert body["severity"] == "major"
    assert body["priority"] == 2
    assert body["ai_suggested_next_action"] == "Route to QA investigation"
    assert "Discoloration" in body["ai_reasoning"]


async def test_send_message_preserves_existing_fields_not_mentioned(
    client: AsyncClient,
) -> None:
    """Mirrors the demo's 'Edit Complaint' scenario: a follow-up message should only
    change what it's actually about, leaving previously-set fields alone."""
    draft_id = await _create_draft(client)
    await client.patch(f"/drafts/{draft_id}", json={"customer_name": "Apollo Pharmacy"})

    response = await client.post(
        f"/drafts/{draft_id}/messages",
        json={"content": "Apollo Pharmacy reported discolored capsules"},
    )

    body = response.json()
    assert body["customer_name"] == "Apollo Pharmacy"  # untouched by this message
    assert body["product_name"] == "Amoxicillin Capsules 500mg"  # newly extracted


async def test_send_message_degrades_gracefully_on_ai_failure(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def failing_graph(message: str, existing_fields: dict) -> dict:
        raise ExternalServiceError("simulated Groq outage")

    monkeypatch.setattr("app.drafts.service.run_log_complaint_graph", failing_graph)
    draft_id = await _create_draft(client)

    response = await client.post(
        f"/drafts/{draft_id}/messages", json={"content": "Something went wrong"}
    )

    assert response.status_code == 200  # degrades gracefully, doesn't 502 the whole request
    history = response.json()["chat_history"]
    assert "couldn't reach the AI service" in history[-1]["content"]


async def test_update_fields_partial(client: AsyncClient) -> None:
    draft_id = await _create_draft(client)

    response = await client.patch(
        f"/drafts/{draft_id}",
        json={"product_name": "Amoxicillin Capsules 500mg", "batch_number": "BMX24601"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["product_name"] == "Amoxicillin Capsules 500mg"
    assert body["batch_number"] == "BMX24601"
    assert body["customer_name"] is None  # untouched


async def test_save_fails_when_required_fields_missing(client: AsyncClient) -> None:
    draft_id = await _create_draft(client)

    response = await client.post(f"/drafts/{draft_id}/save")

    assert response.status_code == 422
    assert "missing required field" in response.json()["detail"]


async def test_save_creates_complaint_and_deletes_draft(client: AsyncClient) -> None:
    draft_id = await _create_draft(client)
    await client.patch(
        f"/drafts/{draft_id}",
        json={
            "product_name": "Amoxicillin Capsules 500mg",
            "batch_number": "BMX24601",
            "customer_name": "Apollo Pharmacy",
            "description": "Discolored capsules reported.",
            "severity": "major",
        },
    )

    save_response = await client.post(f"/drafts/{draft_id}/save")
    assert save_response.status_code == 201
    complaint = save_response.json()
    assert complaint["product_name"] == "Amoxicillin Capsules 500mg"
    assert complaint["severity"] == "major"
    assert complaint["status"] == "new"

    # draft is gone after saving
    get_response = await client.get(f"/drafts/{draft_id}")
    assert get_response.status_code == 404

    # and it now shows up in the real complaints list
    list_response = await client.get("/complaints")
    assert any(c["id"] == complaint["id"] for c in list_response.json())


async def test_get_nonexistent_draft_returns_404(client: AsyncClient) -> None:
    response = await client.get("/drafts/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


async def test_upload_document_extracts_fields(client: AsyncClient) -> None:
    draft_id = await _create_draft(client)
    file_content = b"Apollo Pharmacy reported discolored capsules in the batch."

    response = await client.post(
        f"/drafts/{draft_id}/documents",
        files={"file": ("complaint.txt", file_content, "text/plain")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["product_name"] == "Amoxicillin Capsules 500mg"
    assert body["severity"] == "major"
    history = body["chat_history"]
    assert history[0]["role"] == "user"
    assert "📎 Uploaded document: complaint.txt" == history[0]["content"]


async def test_modify_extracted_data_via_chat_after_upload(client: AsyncClient) -> None:
    """Demo video Step 4: after document extraction, a follow-up chat correction must
    update only what it mentions and leave the rest of the extracted data intact."""
    draft_id = await _create_draft(client)
    await client.post(
        f"/drafts/{draft_id}/documents",
        files={"file": ("complaint.txt", b"discolored capsules reported", "text/plain")},
    )

    response = await client.patch(f"/drafts/{draft_id}", json={"batch_number": "BMX24602"})

    body = response.json()
    assert body["batch_number"] == "BMX24602"  # the correction
    assert body["product_name"] == "Amoxicillin Capsules 500mg"  # preserved from upload
    assert body["severity"] == "major"  # preserved from upload


async def test_upload_unsupported_document_type_returns_422(client: AsyncClient) -> None:
    draft_id = await _create_draft(client)

    response = await client.post(
        f"/drafts/{draft_id}/documents",
        files={"file": ("complaint.docx", b"whatever", "application/msword")},
    )

    assert response.status_code == 422
    assert "Unsupported file type" in response.json()["detail"]
