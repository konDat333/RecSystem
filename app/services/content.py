from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings
from app.db import Movie


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    return SentenceTransformer(settings.embedding_model)


def movie_text(movie: Movie) -> str:
    parts = [movie.title, movie.genres, movie.overview]
    if movie.release_year:
        parts.append(str(movie.release_year))
    return ". ".join(part for part in parts if part)


def embed_texts(texts: list[str]) -> np.ndarray:
    model = get_embedding_model()
    return model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


def content_scores(query: str, movies: list[Movie]) -> np.ndarray:
    if not movies:
        return np.array([])

    texts = [movie_text(movie) for movie in movies]
    vectors = embed_texts([query, *texts])
    query_vector = vectors[0:1]
    movie_vectors = vectors[1:]
    return cosine_similarity(query_vector, movie_vectors).flatten()
