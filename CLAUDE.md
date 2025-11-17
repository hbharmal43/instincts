# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Instincts AI is a FastAPI-based backend that transcribes short-form videos, extracts factual claims using LLMs, verifies them via web search, and prepares responses suitable for Instagram comment replies. The system uses AssemblyAI for transcription (preferred) with OpenRouter audio models as fallback, OpenRouter for LLM reasoning, and Tavily for web search.

## Development Commands

### Setup
```bash
# Install dependencies
poetry install

# Copy environment variables and configure
cp .env.example .env
# Edit .env with required API keys: ASSEMBLYAI_API_KEY, OPENROUTER_API_KEY, TAVILY_API_KEY, DATABASE_URL

# Apply database migrations (if using Supabase/Postgres)
poetry run alembic upgrade head
```

### Running the Server
```bash
# Start development server with hot reload
poetry run uvicorn backend.app.main:app --reload --port 8000

# Start on different port
poetry run uvicorn backend.app.main:app --reload --port 3000
```

### Testing
```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run coverage run -m pytest

# Run specific test pattern
poetry run pytest -k test_transcription

# Run with verbose output
poetry run pytest -s
```

### Code Quality
```bash
# Format code with Black
poetry run black .

# Lint with Ruff
poetry run ruff check .
```

## Architecture

### Request Flow
1. **Video Input** → API receives video URL or file upload at `/api/analyze-video`
2. **Video Resolution** → `video.py` downloads URL or saves upload to local storage
3. **Transcription** → `transcription.py` converts video to audio (ffmpeg), then:
   - Primary path: Upload to AssemblyAI and poll for transcript
   - Fallback path: Base64 encode audio and send to OpenRouter audio-capable model
4. **Claim Extraction** → `fact_check.py:extract_claims()` calls LLM with structured prompt from `prompts.py` to extract factual claims as JSON
5. **Web Search** → `fact_check.py:gather_search_results()` searches Tavily for each claim (max 4 concurrent)
6. **Fact Checking** → `fact_check.py:perform_fact_check()` sends transcript + claims + search results to LLM for verdict
7. **Database Logging** → If `ENABLE_DB_LOGGING=true`, persist results to `fact_checks` table
8. **Response** → Return JSON with `video_summary`, `claims` (each with verdict, explanation, sources), and `raw_transcript`

### Service Layer Architecture
- **`services/transcription.py`**: Handles AssemblyAI upload/polling or OpenRouter audio transcription. Requires ffmpeg for video→audio conversion
- **`services/llm.py`**: OpenRouter API client for chat completions
- **`services/search.py`**: Tavily web search integration
- **`services/fact_check.py`**: High-level orchestrator (`run_fact_check`) that coordinates all services
- **`services/video.py`**: Video file resolution (download URLs, save uploads) and cleanup

### Configuration
All settings are managed through `core/config.py` using `pydantic-settings`. Key environment variables:
- **Transcription**: `ASSEMBLYAI_API_KEY` (preferred), `TRANSCRIPTION_AUDIO_MODEL` (fallback)
- **LLM**: `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` (default: nemotron-4-340b-instruct)
- **Search**: `TAVILY_API_KEY`
- **Database**: `DATABASE_URL`, `ENABLE_DB_LOGGING` (set to `false` to skip Supabase)
- **Storage**: `FILE_STORAGE_DIR` (local temp files)

### Database
- Uses SQLModel for ORM (compatible with SQLAlchemy 2.0)
- Alembic for migrations (migrations should be in `alembic/versions/` but directory is empty)
- Primary table: `fact_checks` with columns for video_url, video_summary, raw_transcript, claims (JSONB)
- Set `ENABLE_DB_LOGGING=false` during development without database

## Development Notes

### FFmpeg Requirement
The system requires ffmpeg on PATH to convert video files to WAV/MP3 before transcription. If ffmpeg is missing, transcription will fail with `TranscriptionError`.

### Transcription Strategy
- **Primary**: AssemblyAI API (faster, more reliable) - uploads audio, polls transcript endpoint
- **Fallback**: OpenRouter audio-capable models (e.g., `google/gemini-2.5-flash`) - base64 encodes audio in request
- Both paths require audio extraction via ffmpeg first

### LLM Prompts
Structured prompts in `core/prompts.py`:
- **CLAIM_EXTRACTION_SYSTEM_PROMPT**: Instructs LLM to extract factual claims (ignores jokes, intros)
- **FACT_CHECK_SYSTEM_PROMPT**: Instructs LLM to judge claims as true/misleading/false/uncertain
- Both require **JSON-only** responses (no markdown, no prose)

### Error Handling
- All service errors inherit from `ServiceError` in `services/exceptions.py`
- API returns 502 Bad Gateway for upstream service failures
- Transcription/LLM/Search errors are logged but may fail the entire request
- DB logging failures are caught and logged but don't fail the request

### File Storage
- Uploads and downloaded videos stored in `FILE_STORAGE_DIR` (default: `./storage`)
- Files are cleaned up after transcription via `video.cleanup_file()`
- Audio conversion creates temporary files that are also cleaned up

### Testing Strategy
- Tests use `pytest` with `asyncio` fixtures (configured in `pyproject.toml`)
- Mock external services (OpenRouter, Tavily, AssemblyAI) to avoid API costs
- Test files mirror `backend/` structure (e.g., `tests/services/`, `tests/routers/`)
- Target >=80% coverage for critical modules

## Common Issues

- **Missing ffmpeg**: Install ffmpeg and ensure it's on PATH. Required for video→audio conversion.
- **AssemblyAI errors**: Check API key and account limits. Large files may exceed plan.
- **OpenRouter 401/429**: Verify API key and model access on account.
- **Tavily quota exceeded**: Reduce `tavily_search_depth` or `max_results`.
- **Database connection errors**: Set `ENABLE_DB_LOGGING=false` if not using Supabase locally.

## Future Work

- Instagram Graph webhook integration for automated mention replies
- Supabase storage for uploaded videos (avoid repeated processing)
- Background queue (Celery/RQ) for long-running analyses
- Retry logic hardening for production
- OpenTelemetry instrumentation
