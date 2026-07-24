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
