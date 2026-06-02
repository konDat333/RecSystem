"""Offline evaluation for content-based, ALS hybrid, and baselines."""

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass

import numpy as np

from app.db import Movie, Rating, SessionLocal, User
from app.services.collaborative import cf_scores_for_user, invalidate_cf_model
from app.services.content import content_scores
from app.services.interest import extract_interests
from scripts.seed_movies import seed


@dataclass
class EvalResult:
    name: str
    precision_at_k: float
    recall_at_k: float


def precision_recall_at_k(recommended_ids: list[int], relevant_ids: set[int], k: int) -> tuple[float, float]:
    top_k = recommended_ids[:k]
    if not top_k:
        return 0.0, 0.0
    hits = len(set(top_k) & relevant_ids)
    precision = hits / k
    recall = hits / len(relevant_ids) if relevant_ids else 0.0
    return precision, recall


def content_recommend(user_prompt: str, movies: list[Movie], exclude_ids: set[int], k: int) -> list[int]:
    candidates = [movie for movie in movies if movie.id not in exclude_ids]
    profile = extract_interests(user_prompt)
    scores = content_scores(profile.expanded_query, candidates)
    ranked = sorted(zip(candidates, scores), key=lambda pair: pair[1], reverse=True)
    return [movie.id for movie, _ in ranked[:k]]


def als_recommend(db, user_id: int, user_prompt: str, movies: list[Movie], exclude_ids: set[int], k: int) -> list[int]:
    candidates = [movie for movie in movies if movie.id not in exclude_ids]
    profile = extract_interests(user_prompt)
    content = content_scores(profile.expanded_query, candidates)
    cf_map = cf_scores_for_user(db, user_id, [movie.id for movie in candidates])
    cf_weight = 0.35

    scored: list[tuple[int, float]] = []
    for idx, movie in enumerate(candidates):
        content_score = float(content[idx])
        cf_score = cf_map.get(movie.id, 0.0)
        final_score = (1 - cf_weight) * content_score + cf_weight * cf_score
        scored.append((movie.id, final_score))

    scored.sort(key=lambda pair: pair[1], reverse=True)
    return [movie_id for movie_id, _ in scored[:k]]


def genre_baseline(user_prompt: str, movies: list[Movie], exclude_ids: set[int], k: int) -> list[int]:
    profile = extract_interests(user_prompt)
    if not profile.genres:
        ranked = sorted(movies, key=lambda movie: movie.popularity, reverse=True)
        return [movie.id for movie in ranked if movie.id not in exclude_ids][:k]

    scored: list[tuple[int, float]] = []
    for movie in movies:
        if movie.id in exclude_ids:
            continue
        movie_genres = {genre.strip() for genre in movie.genres.split(",")}
        overlap = len(movie_genres.intersection(profile.genres))
        scored.append((movie.id, overlap + movie.popularity / 100.0))
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return [movie_id for movie_id, _ in scored[:k]]


def evaluate(k: int = 5) -> list[EvalResult]:
    seed()
    invalidate_cf_model()
    db = SessionLocal()
    movies = db.query(Movie).all()
    users = db.query(Rating.user_id).distinct().all()
    results = {"genre_baseline": [], "content_only": [], "als_hybrid": []}

    for (user_id,) in users:
        ratings = db.query(Rating).filter(Rating.user_id == user_id).all()
        if len(ratings) < 3:
            continue

        shuffled = ratings[:]
        random.shuffle(shuffled)
        split = max(1, int(len(shuffled) * 0.7))
        train = shuffled[:split]
        test = shuffled[split:]
        if not test:
            continue

        relevant = {rating.movie_id for rating in test if rating.score >= 4.0}
        if not relevant:
            continue

        exclude = {rating.movie_id for rating in train}
        user = db.query(User).filter(User.id == user_id).first()
        prompt = user.taste_prompt if user else ""

        for name, recommender in [
            ("genre_baseline", lambda: genre_baseline(prompt, movies, exclude, k)),
            ("content_only", lambda: content_recommend(prompt, movies, exclude, k)),
            ("als_hybrid", lambda: als_recommend(db, user_id, prompt, movies, exclude, k)),
        ]:
            recommended = recommender()
            precision, recall = precision_recall_at_k(recommended, relevant, k)
            results[name].append((precision, recall))

    db.close()
    output: list[EvalResult] = []
    for name, values in results.items():
        if not values:
            output.append(EvalResult(name=name, precision_at_k=0.0, recall_at_k=0.0))
            continue
        precision = float(np.mean([item[0] for item in values]))
        recall = float(np.mean([item[1] for item in values]))
        output.append(EvalResult(name=name, precision_at_k=round(precision, 3), recall_at_k=round(recall, 3)))
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate recommender strategies.")
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()

    print(f"Evaluation @ K={args.k}")
    print("-" * 48)
    for result in evaluate(k=args.k):
        print(f"{result.name:16}  Precision@{args.k}={result.precision_at_k:.3f}  Recall@{args.k}={result.recall_at_k:.3f}")


if __name__ == "__main__":
    main()
