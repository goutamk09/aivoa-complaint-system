import json

from groq import AsyncGroq

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError

settings = get_settings()
_client = AsyncGroq(api_key=settings.groq_api_key)


async def complete_json(system_prompt: str, user_prompt: str) -> dict:
    """Call Groq's chat completion API in JSON mode and parse the result.

    JSON mode (response_format={"type": "json_object"}) is what makes LLM output usable
    as structured data instead of free text we'd have to regex out — the prompt still
    has to describe the exact schema we want, JSON mode just guarantees the *syntax*
    parses.
    """
    try:
        response = await _client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )
    except Exception as exc:
        raise ExternalServiceError(f"Groq API call failed: {exc}") from exc

    content = response.choices[0].message.content or "{}"
    try:
        return json.loads(content)
    except json.JSONDecodeError as exc:
        raise ExternalServiceError(f"Groq returned invalid JSON: {content[:200]}") from exc
