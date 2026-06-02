from __future__ import annotations

import httpx

from app.config import settings

TMDB_BASE = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w500"


class TMDBClient:
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or settings.tmdb_api_key
        if not self.api_key:
            raise ValueError("TMDB_API_KEY is not configured")

    def _get(self, path: str, params: dict | None = None) -> dict:
        query = {"api_key": self.api_key, "language": "en-US"}
        if params:
            query.update(params)
        with httpx.Client(timeout=30.0) as client:
            response = client.get(f"{TMDB_BASE}{path}", params=query)
            response.raise_for_status()
            return response.json()

    def genre_map(self) -> dict[int, str]:
        payload = self._get("/genre/movie/list")
        return {item["id"]: item["name"] for item in payload.get("genres", [])}

    def discover_popular(self, page: int = 1) -> dict:
        return self._get(
            "/discover/movie",
            {
                "sort_by": "popularity.desc",
                "include_adult": "false",
                "page": page,
            },
        )

    def search_movies(self, query: str, page: int = 1) -> dict:
        return self._get("/search/movie", {"query": query, "page": page})


def poster_url(poster_path: str | None) -> str | None:
    if not poster_path:
        return None
    return f"{TMDB_IMAGE_BASE}{poster_path}"


def normalize_tmdb_movie(raw: dict, genre_map: dict[int, str]) -> dict:
    release_date = raw.get("release_date") or ""
    release_year = int(release_date[:4]) if len(release_date) >= 4 else None
    genre_names = [genre_map.get(genre_id, "") for genre_id in raw.get("genre_ids", [])]
    genre_names = [name for name in genre_names if name]

    return {
        "tmdb_id": raw["id"],
        "title": raw.get("title") or raw.get("name") or "Unknown",
        "overview": raw.get("overview") or "",
        "genres": ", ".join(genre_names),
        "release_year": release_year,
        "poster_path": raw.get("poster_path"),
        "popularity": float(raw.get("popularity") or 0.0),
    }
