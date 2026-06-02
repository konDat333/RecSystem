from __future__ import annotations

from sqlalchemy.orm import Session

from app.config import settings
from app.db import Movie
from app.services.tmdb_client import TMDBClient, normalize_tmdb_movie


def sync_tmdb_catalog(db: Session, pages: int = 5) -> dict[str, int]:
    if not settings.tmdb_api_key:
        raise ValueError("TMDB_API_KEY is not configured")

    client = TMDBClient()
    genre_map = client.genre_map()
    inserted = 0
    updated = 0
    seen_tmdb_ids: set[int] = set()

    for page in range(1, pages + 1):
        payload = client.discover_popular(page=page)
        for raw in payload.get("results", []):
            normalized = normalize_tmdb_movie(raw, genre_map)
            tmdb_id = normalized["tmdb_id"]
            if tmdb_id in seen_tmdb_ids:
                continue
            seen_tmdb_ids.add(tmdb_id)

            existing = db.query(Movie).filter(Movie.tmdb_id == tmdb_id).first()
            if existing:
                for key, value in normalized.items():
                    if key != "tmdb_id":
                        setattr(existing, key, value)
                updated += 1
            else:
                db.add(Movie(**normalized))
                inserted += 1

    db.commit()
    total = db.query(Movie).count()
    return {"inserted": inserted, "updated": updated, "total_movies": total}
