# Multilingual AI Content & TTS Copilot (Backend)

Python, FastAPI, PostgreSQL, REST APIs, LLM API, TTS API

A backend service that powers Copilot-style content generation and operational workflows for content teams, exposing RESTful APIs for content creation, editing, and retrieval.

Integrates an LLM API to draft and refine content, paired with a TTS API to convert content into natural speech across European (German, French, Spanish) and Indian regional languages (Tamil, Telugu, Kannada).

Uses a PostgreSQL-backed data layer to persist content, generation history, and per-language voice preferences, with clean, versioned API contracts for downstream use.

Structured with a modular, microservice-oriented architecture so generation, TTS conversion, and persistence layers can scale and be tested independently — see [CLAUDE.md](CLAUDE.md) for the service breakdown.

## Providers

- LLM: Google Gemini — free tier, no card required. Get a key at [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey).
- TTS: gTTS (Google Translate TTS) — completely free, no API key or account needed, and genuinely covers all six languages including Telugu and Kannada. See DECISION-007 in [DECISION_LOG.md](DECISION_LOG.md) for why this replaced OpenAI/ElevenLabs.

## Running locally

```bash
docker compose up --build
```

This starts Postgres, `generation-service` (:8001), `tts-service` (:8002), and `content-service` (:8000, the public API — docs at `/docs`). Copy each service's `.env.example` to `.env` first, and fill in `GEMINI_API_KEY` (generation_service only — tts_service needs no key at all) to get real drafted text instead of stub responses.

## Try it without an API client

`http://localhost:8000/demo/` is a small interactive page — draft content with AI, edit it, pick a language, and hear it spoken back — for anyone who'd rather not use `/docs` directly. Auth is handled silently in the background.

## Deploying to Render

[`render.yaml`](render.yaml) is a Render Blueprint that creates everything in one go: a Postgres 16 database and the three services as Docker web services, all on the free plan in one region.

1. Push this repository to GitHub.
2. In the Render dashboard: **New → Blueprint**, then pick this repository. Render reads `render.yaml` and asks for three values:
   - `GEMINI_API_KEY`: your free key from [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey).
   - `GENERATION_SERVICE_URL`: `https://tts-copilot-generation.onrender.com`
   - `TTS_SERVICE_URL`: `https://tts-copilot-tts.onrender.com`

   Those two URLs assume Render gives each service its own name as the subdomain. If a name is already taken, Render adds a suffix. Once the services exist, check the real URLs on their dashboard pages and update both values on the content service if they differ (no trailing slash).
3. Wait for the first deploy. The content service applies the Alembic migrations itself on start (`RUN_MIGRATIONS=true` → `start.sh`), and `SECRET_KEY` is generated randomly by Render.
4. Open `https://tts-copilot-content.onrender.com/demo/` for the demo page and `/docs` for the API.

What the Blueprint takes care of:

- **Ports:** each container listens on Render's `PORT` (and falls back to 8000/8001/8002 locally, so `docker compose` is unchanged).
- **Database URL:** Render's `postgresql://` connection string is normalized to the installed psycopg2 driver.
- **Audio URLs:** the TTS service builds MP3 links from `RENDER_EXTERNAL_URL`, its public https address, so browsers can play them. An explicit `PUBLIC_BASE_URL` still wins.
- **Secrets:** a `.dockerignore` in each service keeps local `.env` files out of the images. The Gemini key only exists on the generation service.

Things to know about the free plan:

- **Cold starts:** free services sleep when idle. The first request after a pause can take a minute or more, because the content service and then the service it calls may both need to wake up.
- **Audio files are temporary:** MP3s are written to the TTS container's disk, which is wiped on every restart or redeploy. Old audio links stop working; generate the speech again. Durable storage (S3/GCS) would fix this.
- **Free Postgres expires:** Render's free databases are deleted after a limited period. Check Render's current limits, or upgrade the database plan to keep data.
- **No rate limiting yet:** anyone with the demo link can trigger Gemini calls on your key. Keep an eye on usage, or add a limit before sharing the link widely.
- **Migrations on start** are fine with one instance. If you scale the content service to several instances, run `alembic upgrade head` as a separate step instead, so the instances don't race each other.

## Performance

`contents.owner_id`, `generation_history.content_id`, and `audio_assets.content_id` are foreign keys — Postgres indexes primary keys automatically, but not foreign keys, so all three were unindexed. Added indexes via an Alembic migration ([`0002_add_foreign_key_indexes.py`](services/content_service/alembic/versions/0002_add_foreign_key_indexes.py)) and measured the real effect with `EXPLAIN ANALYZE` against 100,000 seeded rows in a live Postgres instance — not estimated.

`next_version()` (called on every `/generate` and `/refine` request) runs `SELECT max(version) FROM generation_history WHERE content_id = ?`:

| Sample | Before (Seq Scan) | After (Index Scan) | Speedup |
|---|---|---|---|
| `content_id` with no history yet (first `/generate` call) | 270.7 ms | 0.47 ms | ~578x |
| `content_id` with existing history | 35.3 ms | 0.40 ms | ~88x |

Both measured with `EXPLAIN (ANALYZE, BUFFERS)` on the exact query the app runs, before and after the index existed, on the same seeded dataset. Methodology, raw query-plan output, and honest caveats about measurement rigor (2 samples on a local machine, not a full statistical benchmark) are in DECISION-009, [DECISION_LOG.md](DECISION_LOG.md).

## Decision log
Every significant architectural or AI-driven change is recorded in [DECISION_LOG.md](DECISION_LOG.md).
