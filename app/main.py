import hashlib
import hmac
import logging

#from altair import value
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.config import settings
from app.database import Base, engine, get_db
from app.models import WhatsAppEvent
from app.services.message_processor import process_incoming_message

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="WhatsApp OpenAI Chatbot", version="1.0.0")
Base.metadata.create_all(bind=engine)


def valid_meta_signature(raw_body: bytes, signature: str | None) -> bool:
    if not signature:
        return False
    digest = hmac.new(
        settings.whatsapp_app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    expected = f"sha256={digest}"
    return hmac.compare_digest(expected, signature)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/webhook")
async def verify_webhook(request: Request):
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == settings.whatsapp_verify_token and challenge:
        return PlainTextResponse(challenge)
    raise HTTPException(status_code=403, detail="Webhook verification failed")


@app.post("/webhook")
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")

    if not valid_meta_signature(raw_body, signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    payload = await request.json()
    logger.info("INCOMING WEBHOOK PAYLOAD: %s", payload)
    new_event_ids = []

    # Meta can batch entries/changes/messages. Ignore delivery status notifications.
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            # Track outgoing WhatsApp message delivery statuses
            for status in value.get("statuses", []):
                logger.info(
                    "WHATSAPP DELIVERY UPDATE: message_id=%s recipient=%s status=%s errors=%s",
                    status.get("id"),
                    status.get("recipient_id"),
                    status.get("status"),
                    status.get("errors", []),
                )
            for message in value.get("messages", []):
                message_id = message.get("id")
                sender = message.get("from")
                message_type = message.get("type", "unknown")

                if not message_id or not sender:
                    continue

                # This starter implementation handles text messages.
                if message_type != "text":
                    continue
                body = message.get("text", {}).get("body", "").strip()
                if not body:
                    continue

                event = WhatsAppEvent(
                    whatsapp_message_id=message_id,
                    sender=sender,
                    message_type=message_type,
                    body=body,
                    status="received",
                )
                db.add(event)
                try:
                    db.commit()
                    db.refresh(event)
                    new_event_ids.append(event.id)
                except IntegrityError:
                    db.rollback()  # Duplicate webhook delivery; do not process twice.

    for event_id in new_event_ids:
        background_tasks.add_task(process_incoming_message, event_id)

    return {"status": "accepted"}


@app.get("/")
def root():
    return {"message": "WhatsApp AI chatbot is running. Configure Meta webhook at /webhook."}
