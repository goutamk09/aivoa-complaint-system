import pytest
from httpx import AsyncClient


@pytest.fixture(autouse=True)
def _mock_completeness_checker(monkeypatch: pytest.MonkeyPatch):
    async def fake_check_completeness(fields: dict) -> dict:
        if fields.get("description"):
            return {"score": 80, "missing_items": ["exact date received"], "notes": "Mostly complete."}
        return {"score": 10, "missing_items": ["everything"], "notes": "Barely anything here."}

    monkeypatch.setattr("app.drafts.service.check_completeness", fake_check_completeness)
    return fake_check_completeness


async def test_completeness_endpoint_returns_score_and_missing_items(
    client: AsyncClient,
) -> None:
    draft = (await client.post("/drafts")).json()
    await client.patch(
        f"/drafts/{draft['id']}", json={"description": "Discolored capsules reported."}
    )

    response = await client.get(f"/drafts/{draft['id']}/completeness")

    assert response.status_code == 200
    body = response.json()
    assert body["score"] == 80
    assert body["missing_items"] == ["exact date received"]
    assert body["notes"] == "Mostly complete."


async def test_completeness_endpoint_on_empty_draft(client: AsyncClient) -> None:
    draft = (await client.post("/drafts")).json()

    response = await client.get(f"/drafts/{draft['id']}/completeness")

    assert response.status_code == 200
    assert response.json()["score"] == 10
