"""Unified LLM client that supports both OpenAI and Anthropic."""

from config import settings


def _call_openai(system_prompt: str, user_prompt: str, temperature: float) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.chat.completions.create(
        model=settings.model,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


def _call_anthropic(system_prompt: str, user_prompt: str, temperature: float) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.model,
        max_tokens=4096,
        temperature=temperature,
        system=system_prompt,
        messages=[
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.content[0].text


def call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
    """Send a prompt to the configured LLM and return the response text."""
    if settings.llm_provider == "anthropic":
        return _call_anthropic(system_prompt, user_prompt, temperature)
    return _call_openai(system_prompt, user_prompt, temperature)
