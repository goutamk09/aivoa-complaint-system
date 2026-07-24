from httpx import AsyncClient

SAMPLE_COMPLAINT = {
    "product_name": "Amoxicillin Capsules 500mg",
    "batch_number": "BMX24601",
    "customer_name": "Apollo Pharmacy",
    "description": "Discolored capsules reported in the batch.",
    "affected_quantity": "24 capsules",
    "severity": "major",
}


async def test_create_complaint(client: AsyncClient) -> None:
    response = await client.post("/complaints", json=SAMPLE_COMPLAINT)
    assert response.status_code == 201
    body = response.json()
    assert body["product_name"] == SAMPLE_COMPLAINT["product_name"]
    assert body["status"] == "new"
    assert body["id"]


async def test_list_complaints(client: AsyncClient) -> None:
    await client.post("/complaints", json=SAMPLE_COMPLAINT)
    response = await client.get("/complaints")
    assert response.status_code == 200
    complaints = response.json()
    assert len(complaints) == 1


async def test_get_complaint_by_id(client: AsyncClient) -> None:
    created = (await client.post("/complaints", json=SAMPLE_COMPLAINT)).json()
    response = await client.get(f"/complaints/{created['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


async def test_get_complaint_not_found(client: AsyncClient) -> None:
    response = await client.get("/complaints/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


async def test_partial_update_preserves_other_fields(client: AsyncClient) -> None:
    """This is the exact behavior the demo video's 'Edit Complaint' AI tool depends on:
    correcting one field must never clobber the others."""
    created = (await client.post("/complaints", json=SAMPLE_COMPLAINT)).json()

    response = await client.patch(
        f"/complaints/{created['id']}",
        json={"batch_number": "BMX24602", "affected_quantity": "48 capsules"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["batch_number"] == "BMX24602"
    assert body["affected_quantity"] == "48 capsules"
    # everything else untouched
    assert body["product_name"] == SAMPLE_COMPLAINT["product_name"]
    assert body["customer_name"] == SAMPLE_COMPLAINT["customer_name"]
    assert body["description"] == SAMPLE_COMPLAINT["description"]


async def test_status_workflow_transitions(client: AsyncClient) -> None:
    created = (await client.post("/complaints", json=SAMPLE_COMPLAINT)).json()
    complaint_id = created["id"]
    assert created["status"] == "new"

    for status in ("under_investigation", "root_cause_identified", "capa_assigned", "closed"):
        response = await client.patch(f"/complaints/{complaint_id}", json={"status": status})
        assert response.status_code == 200
        assert response.json()["status"] == status


async def test_closed_complaint_cannot_be_reopened(client: AsyncClient) -> None:
    created = (await client.post("/complaints", json=SAMPLE_COMPLAINT)).json()
    complaint_id = created["id"]
    await client.patch(f"/complaints/{complaint_id}", json={"status": "closed"})

    response = await client.patch(f"/complaints/{complaint_id}", json={"status": "new"})

    assert response.status_code == 422
    assert "cannot be reopened" in response.json()["detail"]


async def test_closed_complaint_can_still_be_re_saved_with_same_status(
    client: AsyncClient,
) -> None:
    """Sanity check: the terminal-status rule blocks changing status, not re-sending
    the same status (e.g. a client re-submitting a form without diffing first)."""
    created = (await client.post("/complaints", json=SAMPLE_COMPLAINT)).json()
    complaint_id = created["id"]
    await client.patch(f"/complaints/{complaint_id}", json={"status": "closed"})

    response = await client.patch(f"/complaints/{complaint_id}", json={"status": "closed"})

    assert response.status_code == 200


async def test_filter_complaints_by_status(client: AsyncClient) -> None:
    a = (await client.post("/complaints", json=SAMPLE_COMPLAINT)).json()
    b = (await client.post("/complaints", json=SAMPLE_COMPLAINT)).json()
    await client.patch(f"/complaints/{a['id']}", json={"status": "closed"})

    response = await client.get("/complaints", params={"status": "closed"})

    ids = [c["id"] for c in response.json()]
    assert a["id"] in ids
    assert b["id"] not in ids
