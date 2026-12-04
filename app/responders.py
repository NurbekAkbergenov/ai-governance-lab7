"""The live model adapter and a deterministic alternative for the classroom."""

from openai import OpenAI, OpenAIError

from app.service import ModelUnavailable


def openai_reply(messages: list[dict[str, str]], *, api_key: str, model: str) -> str:
    try:
        with OpenAI(api_key=api_key, timeout=30, max_retries=0) as client:
            result = client.chat.completions.create(model=model, messages=messages, store=False)
    except OpenAIError:
        raise ModelUnavailable() from None
    if not result.choices or not result.choices[0].message.content:
        raise ModelUnavailable()
    return result.choices[0].message.content


def offline_reply(messages: list[dict[str, str]]) -> str:
    if "receipt" in messages[-1]["content"].lower():
        return "Look for a receipt in your purchase confirmation. For help with a particular purchase, ask for a human."
    return "I can demonstrate general support. Try asking where to find a receipt."
