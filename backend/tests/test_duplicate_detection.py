from httpx import AsyncClient

SAMPLE_COMPLAINT = {
    "product_name": "Amoxicillin Capsules 500mg",
    "batch_number": "BMX24601",
    "customer_name": "Apollo Pharmacy",
    "description": "Discolored capsules reported in the batch.",
    "affected_quantity": "24 capsules",
    "severity": "major",
}


async def _create_draft_with_fields(client: AsyncClient, fields: dict) -> str:
    draft = (await client.post("/drafts")).json()
    await client.patch(f"/drafts/{draft['id']}", json=fields)
    return draft["id"]


async def test_no_duplicates_when_nothing_matches(client: AsyncClient) -> None:
    draft_id = await _create_draft_with_fields(
        client, {"product_name": "Unique Product", "batch_number": "ZZZ999", "customer_name": "Nobody"}
    )

    response = await client.get(f"/drafts/{draft_id}/duplicates")

    assert response.status_code == 200
    assert response.json() == []


async def test_exact_batch_number_match_is_high_confidence_duplicate(
    client: AsyncClient,
) -> None:
    existing = (await client.post("/complaints", json=SAMPLE_COMPLAINT)).json()

    draft_id = await _create_draft_with_fields(
        client,
        {
            "product_name": "A Different Product",
            "batch_number": "BMX24601",  # same batch number, case varies below
            "customer_name": "Someone Else",
        },
    )

    response = await client.get(f"/drafts/{draft_id}/duplicates")

    matches = response.json()
    assert len(matches) == 1
    assert matches[0]["complaint_id"] == existing["id"]
    assert matches[0]["confidence"] == "high"


async def test_same_product_and_customer_different_batch_is_medium_confidence(
    client: AsyncClient,
) -> None:
    existing = (await client.post("/complaints", json=SAMPLE_COMPLAINT)).json()

    draft_id = await _create_draft_with_fields(
        client,
        {
            "product_name": SAMPLE_COMPLAINT["product_name"],
            "batch_number": "SOMETHING-ELSE",
            "customer_name": SAMPLE_COMPLAINT["customer_name"],
        },
    )

    response = await client.get(f"/drafts/{draft_id}/duplicates")

    matches = response.json()
    assert len(matches) == 1
    assert matches[0]["complaint_id"] == existing["id"]
    assert matches[0]["confidence"] == "medium"
