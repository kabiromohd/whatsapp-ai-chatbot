import logging
import httpx
from app.config import settings

logger = logging.getLogger(__name__)


async def send_whatsapp_message(recipient: str, text: str) -> dict:
    """Send a text message through the WhatsApp Cloud API."""

    url = (
        f"https://graph.facebook.com/{settings.whatsapp_api_version}/"
        f"{settings.whatsapp_phone_number_id}/messages"
    )

    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json",
    }

    chunks = [text[i:i + 3500] for i in range(0, len(text), 3500)] or [""]

    results = []

    async with httpx.AsyncClient(timeout=20.0) as client:
        for chunk in chunks:
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": recipient,
                "type": "text",
                "text": {
                    "preview_url": False,
                    "body": chunk,
                },
            }

            response = await client.post(
                url,
                headers=headers,
                json=payload,
            )

            try:
                result = response.json()
            except ValueError:
                result = {"response_body": response.text}

            logger.info(
                "WhatsApp API response: status=%s recipient=%s response=%s",
                response.status_code,
                recipient,
                result,
            )

            response.raise_for_status()
            results.append(result)

    return {"messages": results}
