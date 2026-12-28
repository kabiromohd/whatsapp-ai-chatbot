from openai import OpenAI
from app.config import settings

client = OpenAI(api_key=settings.openai_api_key)


def generate_reply(history: list[dict[str, str]]) -> str:
    """Generate an answer from the recent conversation history."""
    response = client.responses.create(
        model=settings.openai_model,
        instructions=settings.system_prompt,
        input=history,
        max_output_tokens=settings.max_output_tokens,
        store=False,
    )
    answer = (response.output_text or "").strip()
    return answer or "Sorry, I couldn't generate a response. Please try again."
