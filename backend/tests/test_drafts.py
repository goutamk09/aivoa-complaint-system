from httpx import AsyncClient


async def _create_draft(client: AsyncClient) -> str:
    response = await client.post("/drafts")
    assert response.status_code == 201
    return response.json()["id"]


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
    history = response.json()["chat_history"]
    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "Apollo Pharmacy reported discolored capsules"
    assert history[1]["role"] == "assistant"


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
