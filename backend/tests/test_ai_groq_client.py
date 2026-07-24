import pytest

from app.ai import groq_client
from app.core.exceptions import ExternalServiceError


class _FakeMessage:
    def __init__(self, content: str) -> None:
        self.content = content


class _FakeChoice:
    def __init__(self, content: str) -> None:
        self.message = _FakeMessage(content)


class _FakeResponse:
    def __init__(self, content: str) -> None:
        self.choices = [_FakeChoice(content)]


async def test_complete_json_parses_valid_response(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_create(**kwargs):
        return _FakeResponse('{"severity": "major"}')

    monkeypatch.setattr(groq_client._client.chat.completions, "create", fake_create)

    result = await groq_client.complete_json("system", "user")

    assert result == {"severity": "major"}


async def test_complete_json_raises_external_service_error_on_api_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_create(**kwargs):
        raise RuntimeError("simulated network failure")

    monkeypatch.setattr(groq_client._client.chat.completions, "create", fake_create)

    with pytest.raises(ExternalServiceError):
        await groq_client.complete_json("system", "user")


async def test_complete_json_raises_external_service_error_on_invalid_json(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_create(**kwargs):
        return _FakeResponse("not valid json")

    monkeypatch.setattr(groq_client._client.chat.completions, "create", fake_create)

    with pytest.raises(ExternalServiceError):
        await groq_client.complete_json("system", "user")
