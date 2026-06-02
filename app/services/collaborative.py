from __future__ import annotations

from dataclasses import dataclass

import implicit
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Rating


@dataclass
class ALSModelState:
    model: implicit.als.AlternatingLeastSquares
    user_ids: list[int]
    movie_ids: list[int]
    matrix: csr_matrix


_model_state: ALSModelState | None = None
_ratings_version: int = -1


def _ratings_count(db: Session) -> int:
    return db.query(Rating).count()


def invalidate_cf_model() -> None:
    global _model_state, _ratings_version
    _model_state = None
    _ratings_version = -1


def _build_user_item_matrix(db: Session) -> tuple[list[int], list[int], csr_matrix]:
    ratings = db.query(Rating).all()
    if not ratings:
        return [], [], csr_matrix((0, 0), dtype=np.float32)

    user_ids = sorted({rating.user_id for rating in ratings})
    movie_ids = sorted({rating.movie_id for rating in ratings})
    user_index = {user_id: idx for idx, user_id in enumerate(user_ids)}
    movie_index = {movie_id: idx for idx, movie_id in enumerate(movie_ids)}

    rows: list[int] = []
    cols: list[int] = []
    data: list[float] = []
    for rating in ratings:
        rows.append(user_index[rating.user_id])
        cols.append(movie_index[rating.movie_id])
        data.append(float(rating.score))

    matrix = csr_matrix(
        (np.array(data, dtype=np.float32), (rows, cols)),
        shape=(len(user_ids), len(movie_ids)),
        dtype=np.float32,
    )
    return user_ids, movie_ids, matrix


def _train_als_model(db: Session) -> ALSModelState | None:
    user_ids, movie_ids, matrix = _build_user_item_matrix(db)
    if matrix.shape[0] == 0 or matrix.nnz == 0:
        return None

    model = implicit.als.AlternatingLeastSquares(
        factors=settings.als_factors,
        iterations=settings.als_iterations,
        random_state=42,
        use_gpu=False,
    )
    model.fit(matrix)
    return ALSModelState(model=model, user_ids=user_ids, movie_ids=movie_ids, matrix=matrix)


def get_als_model(db: Session) -> ALSModelState | None:
    global _model_state, _ratings_version

    current_count = _ratings_count(db)
    if _model_state is not None and _ratings_version == current_count:
        return _model_state

    _model_state = _train_als_model(db)
    _ratings_version = current_count
    return _model_state


def _normalize_prediction(raw_score: float) -> float:
    # Map latent dot-products to [0, 1] for hybrid blending.
    return float(max(0.0, min(1.0, (raw_score + 2.0) / 4.0)))


def cf_scores_for_user(db: Session, user_id: int, candidate_movie_ids: list[int]) -> dict[int, float]:
    state = get_als_model(db)
    if state is None or not candidate_movie_ids:
        return {movie_id: 0.0 for movie_id in candidate_movie_ids}

    if user_id not in state.user_ids:
        return {movie_id: 0.0 for movie_id in candidate_movie_ids}

    user_idx = state.user_ids.index(user_id)
    movie_index = {movie_id: idx for idx, movie_id in enumerate(state.movie_ids)}
    user_factors = state.model.user_factors[user_idx]

    scores: dict[int, float] = {}
    for movie_id in candidate_movie_ids:
        if movie_id not in movie_index:
            scores[movie_id] = 0.0
            continue
        item_idx = movie_index[movie_id]
        item_factors = state.model.item_factors[item_idx]
        raw_score = float(np.dot(user_factors, item_factors))
        scores[movie_id] = _normalize_prediction(raw_score)
    return scores


def count_user_ratings(db: Session, user_id: int) -> int:
    return db.query(Rating).filter(Rating.user_id == user_id).count()


def find_similar_users(db: Session, user_id: int, top_k: int = 3) -> list[tuple[int, float]]:
    state = get_als_model(db)
    if state is None or user_id not in state.user_ids:
        return []

    user_idx = state.user_ids.index(user_id)
    user_factors = state.model.user_factors[user_idx : user_idx + 1]
    similarities = cosine_similarity(user_factors, state.model.user_factors).flatten()

    ranked = sorted(
        (
            (other_user_id, float(sim))
            for other_user_id, sim in zip(state.user_ids, similarities)
            if other_user_id != user_id
        ),
        key=lambda item: item[1],
        reverse=True,
    )
    return [(other_user_id, sim) for other_user_id, sim in ranked if sim > 0][:top_k]
