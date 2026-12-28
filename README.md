# Relocation Rental Radar

[![Rental Radar CI](https://github.com/Fedodor/tg_bot_idealista/actions/workflows/ci.yml/badge.svg)](https://github.com/Fedodor/tg_bot_idealista/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-007E71?style=flat-square&logo=fastapi&logoColor=white)
![aiogram](https://img.shields.io/badge/aiogram-16719E?style=flat-square&logo=telegram&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-1767B8?style=flat-square&logo=docker&logoColor=white)

A bilingual Telegram bot that helps people moving to Barcelona compare rental listings. It matches homes to a budget, explains the score and highlights possible risks in English or Russian.

**Beta** · Python 3.12 · FastAPI · aiogram · PostgreSQL 16 · SQLAlchemy · Alembic · Ollama

## Try the ranking offline

Use the bundled sample listings to run the real importer, duplicate detection, filters and scoring. This path needs no API keys, database, Telegram account or language model.

```bash
git clone https://github.com/Fedodor/tg_bot_idealista.git
cd tg_bot_idealista
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell users can run .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m scripts.dry_run_demo
```

With a €1,000 monthly budget and two preferred districts, the sample run gives these results.

| Listing | Price | Match | Why |
| --- | ---: | ---: | --- |
| Studio in Gràcia | €950 | 60/100 | Within budget, furnished, short description |
| Room near Sagrada Família | €550 | 70/100 | Larger budget margin, furnished, short description |

The score reflects preferences. A separate local model can flag suspicious terms when running the full bot. Its advice requires human review.

## Explore the FastAPI endpoints

The ranking API works without a bot token or a database. Start it locally and open [interactive documentation](http://127.0.0.1:8123/docs).

```bash
python -m uvicorn app.api:app --host 127.0.0.1 --port 8123
```

Try a lower budget, then submit your own candidates.

```bash
curl 'http://127.0.0.1:8123/v1/demo?budget=700'

curl http://127.0.0.1:8123/v1/rank \
  -H 'Content-Type: application/json' \
  -d '{
    "preferences": {"max_price": 900, "preferred_areas": ["Gràcia"]},
    "listings": [
      {"title": "Sunny studio", "price": 850, "district": "Gràcia"},
      {"title": "Larger apartment", "price": 1200}
    ]
  }'
```

The second request returns only the studio, with a score of 50. It gains points for location and budget and loses points for an empty description. A batch accepts 1–100 candidates. The API processes these in memory and has no access to Telegram accounts. Run `python -m pytest tests/test_api.py` to verify this path separately.

## How a listing becomes an alert

```mermaid
flowchart LR
    A[Approved source adapters] --> B[Normalize and deduplicate]
    B --> C[(PostgreSQL)]
    C --> D[Filter and score]
    D --> E[Local analysis]
    E --> F[Reserve notification]
    F --> G[Telegram]
```

- **Import** — manual CSV and JSON files need an external ID, URL, title and price. Live adapters require a suitable RapidAPI subscription. Source availability varies. User-submitted URLs are planned.
- **Matching** — the worker checks location, rental type and price before scoring. A unique user/listing pair prevents duplicate matches across searches.
- **Delivery** — each sender locks the match and commits a pending notification before contacting Telegram. An explicit rate limit permits a later retry. An ambiguous timeout leaves the claim pending, so a worker cannot silently send another copy. This trades automatic recovery for duplicate prevention. Review unresolved pending claims manually before retrying.
- **Privacy** — the analysis service removes phone numbers and emails from listing text before local processing. Users can request deletion with `/delete_me`.

## Local setup and verification

Use a fresh development database. The example configuration points to the Compose PostgreSQL service on host port 5433.

```bash
cp .env.example .env
docker compose up -d --wait db
python -m alembic upgrade head
python -m pytest -q
```

Tests use synthetic data and fake Telegram responses. Integration tests wrap worker commits in a transaction and roll it back.

For a live session, set `TELEGRAM_BOT_TOKEN` and `RAPID_API` in the untracked `.env`. Check that the selected Ollama model matches `OLLAMA_MODEL` (the example uses llama3).

```bash
docker compose up -d ollama redis
docker compose exec ollama ollama pull llama3
python -m app.main
```

[Matching rules](app/services/matching.py) · [Scoring](app/services/scoring.py) · [Worker orchestration](app/workers/orchestrator.py) · [Tests](tests)
