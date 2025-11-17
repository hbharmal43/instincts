# Runbook: Instincts AI Backend

This guide walks through configuring and running the FastAPI service end-to-end, including the AssemblyAI transcription + OpenRouter fact-checking pipeline.

## 1. Prerequisites
- Python 3.11 and [Poetry](https://python-poetry.org/docs/#installation).
- [FFmpeg](https://ffmpeg.org/download.html) available on your PATH (required to convert videos into WAV/MP3 audio before uploading to AssemblyAI or the OpenRouter fallback).
- Access tokens/API keys:
  - `ASSEMBLYAI_API_KEY` (preferred transcription path) and optional `ASSEMBLYAI_SPEECH_MODEL`.
  - `OPENROUTER_API_KEY` with access to a reasoning model (e.g., `openrouter/nvidia/nemotron-4-340b-instruct`) and, if you want the fallback audio flow, an audio-capable model (e.g., `google/gemini-2.5-flash`).
  - `TAVILY_API_KEY` (or update `search_web` to use another provider).
  - Database connection string for Postgres/Supabase.

## 2. Environment Setup
```bash
cp .env.example .env  # or copy manually on Windows
```
Edit `.env` and set:
- `DATABASE_URL` (e.g., Supabase connection string)
- `ASSEMBLYAI_API_KEY` and optional `ASSEMBLYAI_SPEECH_MODEL`
- `OPENROUTER_API_KEY`
- `OPENROUTER_MODEL` (default Nemotron; also update `TRANSCRIPTION_AUDIO_MODEL` only if you plan to rely on the OpenRouter audio fallback)
- `TRANSCRIPTION_AUDIO_MODEL` (audio-capable, e.g., `google/gemini-2.5-flash`) for fallback transcription
- `TAVILY_API_KEY`
- `FILE_STORAGE_DIR` (local path for temp uploads)
- `ENABLE_DB_LOGGING` (set to `false` when developing without Supabase)

## 3. Install Dependencies
```bash
poetry install
```
This creates a virtual environment and installs runtime + dev dependencies.

## 4. Apply Database Migrations
```bash
poetry run alembic upgrade head
```
Adds the `fact_checks` table (skip this step or set `ENABLE_DB_LOGGING=false` if you don't want Supabase logging locally).

## 5. Run the Development Server
```bash
poetry run uvicorn backend.app.main:app --reload --port 8000
```
Visit <http://localhost:8000> to use the minimal UI.

## 6. Smoke Test the API
Use curl or HTTPie to invoke `POST /api/analyze-video`:
```bash
curl -X POST \
  -F "video_url=https://example.com/sample.mp4" \
  http://localhost:8000/api/analyze-video
```
For file uploads:
```bash
curl -X POST \
  -F "upload=@./fixtures/sample.mp4" \
  http://localhost:8000/api/analyze-video
```
Expect JSON with `video_summary`, `claims`, and `raw_transcript`. Errors surface as `502` with details if upstream services fail.

## 7. Running Tests
```bash
poetry run pytest
```
Add `-s` or `-k <pattern>` to focus on specific suites; use `poetry run coverage run -m pytest` for coverage.

## 8. Common Issues
- **Missing ffmpeg**: `TranscriptionError` complaining about conversion. Install ffmpeg so we can extract the audio track before uploading.
- **AssemblyAI issues**: `AssemblyAI upload failed` or `timed out` errors usually mean the API key is wrong or the file is larger than your plan allows.
- **OpenRouter 401/429**: ensure the API key is valid and models are enabled on your account.
- **Tavily quota exceeded**: reduce `max_results` or swap providers.
- **Large uploads**: adjust `FILE_STORAGE_DIR` to point to a drive with ample space; temp files are cleaned after each run.

## 9. Next Steps
- Configure Instagram webhook ingestion to reuse `run_fact_check` for automated replies.
- Add background queues (Celery/RQ) if analyses take longer than a single HTTP request budget.
- Instrument logging/metrics (e.g., OpenTelemetry) before moving to production.
