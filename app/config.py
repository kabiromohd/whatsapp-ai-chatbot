from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str
    openai_model: str = "gpt-6.2-sol"

    whatsapp_access_token: str
    whatsapp_phone_number_id: str
    whatsapp_verify_token: str
    whatsapp_app_secret: str
    whatsapp_api_version: str = "v27.0"

    database_url: str = "postgresql+psycopg://chatbot:chatbot@db:5432/whatsapp_bot"
    system_prompt: str = (
        "You are a helpful WhatsApp assistant. Be friendly, accurate and concise. "
        "Use plain text and avoid Markdown tables because messages are read on mobile. "
        "If you do not know something, say so. Do not invent facts."
    )
    conversation_history_limit: int = 12
    max_output_tokens: int = 700

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
