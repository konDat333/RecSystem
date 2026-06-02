# RecSystem

Hybrid movie recommender with a **Python / ML** focus — built for portfolio demos.

Describe your taste in natural language, get explainable recommendations, rate movies, and let **ALS collaborative filtering** refine results over time.

![RecSystem Streamlit demo](docs/demo.png)

## Highlights

| Feature | Implementation |
|---------|----------------|
| Interest extraction | **LLM structured JSON** (OpenAI) with rules fallback |
| Content-based ML | Sentence embeddings (`all-MiniLM-L6-v2`) + cosine similarity |
| Collaborative filtering | **ALS matrix factorization** (`implicit`) |
| Hybrid ranker | Adaptive blend: content + ALS + genre boost + avoid penalties |
| Catalog | Local seed data + **TMDB API** sync |
| Evaluation | Offline `Precision@K` / `Recall@K` vs baselines |
| Demo UI | Streamlit with posters, scores, and explanations |
| Deploy | Docker Compose (API + UI) |

## Architecture

```mermaid
flowchart LR
    Prompt[Taste prompt] --> LLM[LLM / rules extractor]
    LLM --> Content[Embedding content score]
    Ratings[User ratings] --> ALS[ALS factorization]
    TMDB[TMDB catalog] --> DB[(SQLite)]
    DB --> Content
    DB --> ALS
    Content --> Hybrid[Hybrid ranker]
    ALS --> Hybrid
    Hybrid --> UI[Streamlit UI]
```

## Offline evaluation

Hold-out test on demo users (`alice`, `bob`, `carol`), `@K=5`:

| Model | Precision@5 | Recall@5 | Notes |
|-------|-------------|----------|-------|
| Genre baseline | **0.300** | **1.000** | Keyword genre overlap + popularity |
| Content only | 0.100 | 0.500 | Embeddings from taste prompt |
| **ALS hybrid** | **0.300** | **1.000** | 65% content + 35% ALS |

Run locally:

```bash
python -m ml.evaluate --k 5
```

> Small catalog + few demo users — metrics illustrate the evaluation pipeline. Scale up with TMDB sync and more ratings for stronger CF signal.

## Quick start (local)

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
copy .env.example .env
python scripts\seed_movies.py
uvicorn app.main:app --reload
```

Second terminal:

```bash
streamlit run streamlit_app.py
```

- API docs: http://127.0.0.1:8000/docs  
- UI: http://127.0.0.1:8501  
- Demo users: `alice`, `bob`, `carol` (IDs 1–3)

### Optional: TMDB catalog

1. Get a free key at https://www.themoviedb.org/settings/api  
2. Add to `.env`: `TMDB_API_KEY=...`  
3. Sync:

```bash
python scripts/sync_tmdb.py --pages 5
# or POST /api/admin/sync-tmdb?pages=5
```

### Optional: LLM interest extraction

Add to `.env`:

```env
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
# OPENAI_BASE_URL=https://...   # optional, for compatible providers
```

Without a key, the system falls back to multilingual rule-based extraction.

## Docker

```bash
copy .env.example .env
docker compose up --build
```

- API: http://localhost:8000  
- UI: http://localhost:8501  

Set `TMDB_API_KEY` in `.env` to auto-sync catalog on startup.

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Status, TMDB/LLM config |
| POST | `/api/users` | Create user + taste prompt |
| GET | `/api/users/{id}/interests` | Structured interest profile |
| GET | `/api/users/{id}/recommendations` | Hybrid top-K recommendations |
| POST | `/api/ratings` | Rate a movie (1–5), retrains ALS cache |
| GET | `/api/movies` | Browse catalog |
| POST | `/api/admin/sync-tmdb` | Import popular movies from TMDB |

## Project structure

```
recSystem/
├── app/
│   ├── api/              # FastAPI routes
│   └── services/
│       ├── llm_interest.py
│       ├── content.py
│       ├── collaborative.py   # ALS
│       ├── hybrid.py
│       ├── catalog.py         # TMDB sync
│       └── tmdb_client.py
├── ml/evaluate.py
├── scripts/
│   ├── seed_movies.py
│   └── sync_tmdb.py
├── streamlit_app.py
├── docker-compose.yml
└── docs/demo.png
```

## Resume one-liner

> Hybrid movie recommender with LLM taste profiling, semantic content retrieval, ALS collaborative filtering, TMDB catalog sync, and offline evaluation.

## Roadmap

- [ ] Precompute movie embeddings for large catalogs
- [ ] PostgreSQL + Redis in production
- [ ] A/B testing hybrid weights
- [ ] Record a GIF walkthrough for README
