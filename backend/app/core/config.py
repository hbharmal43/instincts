from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration sourced from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Instincts AI"
    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./instincts.db"

    file_storage_dir: str = "./storage"

    # Transcription via AssemblyAI (preferred) or fallback OpenRouter audio models
    transcription_audio_model: str | None = "google/gemini-2.5-flash"
    transcription_target_format: str = "wav"
    assemblyai_api_key: str | None = None
    assemblyai_base_url: str = "https://api.assemblyai.com"
    assemblyai_speech_model: str = "universal"
    transcription_poll_interval_seconds: int = 3
    transcription_max_wait_seconds: int = 600
    transcription_system_prompt: str = (
        "You are a meticulous transcription assistant. Return verbatim text with punctuation."
    )
    transcription_user_prompt: str = "Please transcribe this audio file."

    # OpenRouter / LLM
    openrouter_api_key: str | None = None
    openrouter_model: str = "nemotron-4-340b-instruct"
    openrouter_referer: str = "https://instincts.ai"
    openrouter_app_title: str = "Instincts AI"

    # Video understanding and summarization (Gemini supports video + audio)
    summary_model: str = "google/gemini-2.5-flash"

    # Web search
    tavily_api_key: str | None = None
    tavily_search_depth: str = "basic"

    # Instagram future integration
    instagram_app_id: str | None = None
    instagram_app_secret: str | None = None
    instagram_access_token: str | None = None

    # Supabase / Postgres logging
    supabase_url: str | None = None
    supabase_service_role_key: str | None = None
    enable_db_logging: bool = True

    request_timeout_seconds: int = 120

    def storage_path(self) -> Path:
        path = Path(self.file_storage_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()
