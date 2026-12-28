# WhatsApp AI Chatbot with OpenAI

A Python/FastAPI starter project that connects Meta WhatsApp Cloud API to the OpenAI Responses API and stores conversation history in PostgreSQL.

<img width="1536" height="1024" alt="diagram" src="https://github.com/user-attachments/assets/30db99a2-9d17-4573-8e03-71992e31b8c9" />

## 1. Prerequisites

- Python 3.12+ (or Docker Desktop / Docker Engine)
- Docker Compose
- An OpenAI API key with API billing enabled
- A Meta Developer account and a WhatsApp Business Platform app/phone number

## 2. Configure environment
Clone project repo and also run the following commands:
```
git clone https://github.com/kabiromohd/whatsapp-ai-chatbot.git

cd whatsapp-ai-chatbot

python3 -m venv venv

source venv/bin/activate

pip install -r requirements.txt
```

then

```bash
cp .env.example .env
```

Edit ```.env``` and set your OpenAI key and Meta credentials. Set ```OPENAI_MODEL``` to a model available to your OpenAI API project. The default is an example; change it if that model is not enabled for your account.

Never commit `.env` or expose your access token.

#### WHATSAPP_VERIFY_TOKEN
You generate this yourself, you do not obtain this from Meta.

On your Ubuntu/WSL2 terminal, run:
```
openssl rand -hex 32
```

Example output:
```a83f91d8b7c2e4f6a91d...```

Copy the generated value into your .env:

## 3. Start the application

```bash
docker compose up --build -d
docker compose logs -f api
```

Check:

```bash
curl http://localhost:8000/health
```

Expected:

```json
{"status":"ok"}
```

The database tables are created automatically on startup for this learning starter. For production, use Alembic migrations.

## 4. Expose a public HTTPS webhook

Meta needs a publicly reachable HTTPS callback URL. During local development, expose port 8000 with a trusted HTTPS tunnel such as ngrok:

```bash
ngrok http 8000
```

Copy the HTTPS forwarding URL, then use:

`https://YOUR-PUBLIC-HOST/webhook`

The verify token in the Meta dashboard must exactly match `WHATSAPP_VERIFY_TOKEN` in `.env`.

## 5. Configure Meta WhatsApp

1. Open https://developers.facebook.com/ and create a Meta app.
2. Add the WhatsApp product/use case and follow the setup wizard.
3. Obtain the WhatsApp access token, Phone Number ID and WhatsApp Business Account details.
4. Set the webhook callback URL to `https://YOUR-PUBLIC-HOST/webhook`.
5. Enter the same verify token configured in `.env`.
6. Verify and subscribe the webhook to the `messages` field.
7. Add your own WhatsApp number as a test recipient if using the test number.
8. Send a message to the test business number.

For production, use a long-lived System User token with only the permissions required by your application. Review Meta's current onboarding and token guidance.

## 6. Message flow

1. Meta sends a webhook GET request to verify the callback.
2. A customer sends a WhatsApp text message.
3. Meta sends a signed POST webhook to `/webhook`.
4. The application validates `X-Hub-Signature-256`.
5. The message is stored with a unique WhatsApp message ID to prevent duplicate processing.
6. A background task loads recent conversation history from PostgreSQL.
7. The OpenAI Responses API generates a reply.
8. The user and assistant messages are persisted.
9. The reply is sent through the WhatsApp Cloud API.

## 7. Useful commands

```bash
docker compose ps
docker compose logs -f api
docker compose logs -f db
docker compose down
docker compose down -v
```

`docker compose down -v` deletes the PostgreSQL volume and its data.

## 8. Important production hardening

This is an end-to-end learning starter, not a fully hardened production deployment. Before serving real customers:

- Move webhook processing to a durable queue (Celery/RQ/Redis, SQS, RabbitMQ, etc.). FastAPI in-process background tasks can be lost if the container restarts.
- Use Alembic migrations instead of `create_all`.
- Add retry/backoff and a dead-letter queue for failed OpenAI and WhatsApp API calls.
- Add rate limits, abuse controls, user opt-out handling and request-size limits.
- Store secrets in a secret manager, rotate tokens and restrict database/network access.
- Add structured logs, metrics, tracing and alerting. Avoid logging message contents or credentials.
- Add tests for webhook signature validation, duplicate events, API failures and conversation isolation.
- Handle image, audio, document and interactive message types if required.
- Respect WhatsApp's customer-service window and approved template requirements for business-initiated messages.
- Review privacy, consent, retention and applicable data-protection requirements.
- Consider an outbox pattern so a persisted reply can be retried safely if WhatsApp delivery fails.

## 9. Current limitations

- Processes incoming text messages only; media and interactive messages are ignored.
- The sample processes messages sequentially per event but does not guarantee ordering for concurrent messages from one sender.
- The model name is configurable; use a model actually enabled for your API project.
- Meta may change supported Graph API versions. Keep `WHATSAPP_API_VERSION` aligned with the version supported by your app.
