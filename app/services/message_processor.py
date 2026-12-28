import logging
from sqlalchemy import select
from app.database import SessionLocal
from app.models import ChatMessage, WhatsAppEvent
from app.config import settings
from app.services.openai_service import generate_reply
from app.services.whatsapp_service import send_whatsapp_message

logger = logging.getLogger(__name__)


async def process_incoming_message(event_id: int):
    """Load recent context, call OpenAI, persist the answer and reply on WhatsApp."""
    db = SessionLocal()
    try:
        event = db.get(WhatsAppEvent, event_id)
        if not event or event.status != "received":
            return

        event.status = "processing"
        db.commit()

        db.add(ChatMessage(sender=event.sender, role="user", content=event.body))
        db.commit()

        rows = db.execute(
            select(ChatMessage)
            .where(ChatMessage.sender == event.sender)
            .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
            .limit(settings.conversation_history_limit)
        ).scalars().all()

        history = [
            {"role": row.role, "content": row.content}
            for row in reversed(rows)
        ]

        answer = generate_reply(history)
        db.add(ChatMessage(sender=event.sender, role="assistant", content=answer))
        db.commit()

        await send_whatsapp_message(event.sender, answer)
        event.status = "sent"
        db.commit()

    except Exception:
        logger.exception("Failed to process WhatsApp event %s", event_id)
        db.rollback()
        event = db.get(WhatsAppEvent, event_id)
        if event:
            event.status = "failed"
            db.commit()
    finally:
        db.close()
