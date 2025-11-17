# Repository Guidelines

## Project Structure & Module Organization
- `backend/` hosts the FastAPI app: `routers/` for HTTP handlers, `services/` for AI/web tooling, `schemas/` for Pydantic DTOs, and `db/` for SQLModel + migrations.
- `frontend/` (optional SPA) contains lightweight React/Tailwind UI assets served via FastAPI. Shared types live in `frontend/src/lib/`.
- `tests/` mirrors the backend layout (`tests/services/`, `tests/routers/`) and includes fixtures for mocked OpenRouter, Tavily, and Supabase calls.

## Build, Test, and Development Commands
- `poetry install` — sync runtime + dev dependencies.
- `poetry run uvicorn backend.main:app --reload` — start the API with hot reload.
- `poetry run pytest` — execute the entire test suite.
- `poetry run alembic upgrade head` — apply pending DB migrations before local runs or deployments.

## Coding Style & Naming Conventions
- Follow PEP 8 with Black formatting (`poetry run black .`) and Ruff linting (`poetry run ruff check .`). Use 4‑space indentation.
- Modules and packages use `snake_case`; classes use `PascalCase`; async service functions use imperative verbs (`transcribe_video`).
- Environment variables belong in `.env` plus `.env.example`; reference via `pydantic-settings`.

## Testing Guidelines
- Prefer pytest with `asyncio` fixtures; name tests `test_<unit_under_test>`. Place integration tests under `tests/integration/` and mark them with `@pytest.mark.integration`.
- Ensure new services include mocked tests covering success + failure paths, especially for LLM/search fallbacks.
- Target >=80% coverage (`poetry run coverage xml`) for critical modules (`services/`, `routers/`).

## Commit & Pull Request Guidelines
- Use conventional commits (`feat: add transcription worker`, `fix: handle tavily timeouts`). Group multiple small tweaks into a single commit when possible.
- PRs must describe motivation, implementation notes, test evidence, and any follow-up tasks. Link tracking issues and attach screenshots or sample JSON responses when UI changes apply.

## Security & Configuration Tips
- Never commit API keys; rely on `.env` + deployment secret stores. Rotate OpenRouter/Tavily/AssemblyAI credentials quarterly.
- Log redacted identifiers only. Scrub video URLs and Instagram comment IDs when storing analytics unless required for debugging.
- Transcription defaults to AssemblyAI (`ASSEMBLYAI_API_KEY`); `TRANSCRIPTION_AUDIO_MODEL` + `ffmpeg` are kept as a fallback via OpenRouter audio-capable models.
- Set `ENABLE_DB_LOGGING=false` to bypass Supabase logging locally; turn it on in environments where the `fact_checks` table exists.
