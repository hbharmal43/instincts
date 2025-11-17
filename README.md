# Instincts AI

FastAPI-based backend that transcribes short-form videos via AssemblyAI, extracts factual claims with OpenRouter LLMs, verifies them via web search, and prepares responses suitable for Instagram comment replies.

## Getting Started

1. Install Poetry and Python 3.11.
2. `cp .env.example .env` and populate secrets (OpenRouter, AssemblyAI, Tavily, DB, etc.). Set `ASSEMBLYAI_API_KEY` (preferable transcription path) and `OPENROUTER_MODEL` for reasoning; keep `TRANSCRIPTION_AUDIO_MODEL` as a fallback audio-capable model.
3. Install [FFmpeg](https://ffmpeg.org/) so we can extract WAV/MP3 audio from uploaded videos (AssemblyAI accepts the converted audio upload).
4. `poetry install`
5. (Optional) `poetry run alembic upgrade head` to create the `fact_checks` table if `ENABLE_DB_LOGGING=true`.
6. `poetry run uvicorn backend.app.main:app --reload`

Visit http://localhost:8000 to use the minimal UI.

## Testing

Run `poetry run pytest` for the suite or `poetry run coverage run -m pytest` to collect metrics.

## Project Layout

```
backend/
  app/
    api/           # FastAPI routers
    core/          # settings, prompts
    services/      # transcription, LLM, search, orchestration
    schemas/       # Pydantic models
    models/        # SQLModel tables
    db/            # session + migrations helpers
    templates/     # Jinja templates for UI
    static/        # JS/CSS assets
frontend/          # placeholder for richer UI if needed later
tests/             # pytest suites
```

## Future Work

- Hook Instagram Graph webhooks to trigger fact-checking from mentions.
- Add Supabase storage for uploads and caching to avoid repeated work.
- Harden retry logic + monitoring for production workloads.
