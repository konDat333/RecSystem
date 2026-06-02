from sqlalchemy.orm import Session

from app.db import Movie, Rating, User
from app.schemas import InterestProfile, MovieOut, RecommendationItem, RecommendationResponse
from app.services.collaborative import cf_scores_for_user, count_user_ratings, find_similar_users
from app.services.content import content_scores
from app.services.interest import extract_interests
from app.services.tmdb_client import poster_url


def _genre_boost(movie: Movie, profile: InterestProfile) -> float:
    if not profile.genres:
        return 0.0
    movie_genres = {genre.strip() for genre in movie.genres.split(",") if genre.strip()}
    overlap = movie_genres.intersection(profile.genres)
    return len(overlap) / max(len(profile.genres), 1)


def _avoid_penalty(movie: Movie, profile: InterestProfile) -> float:
    if not profile.avoid_genres:
        return 0.0
    movie_genres = {genre.strip() for genre in movie.genres.split(",") if genre.strip()}
    overlap = movie_genres.intersection(profile.avoid_genres)
    return 0.35 * len(overlap)


def _movie_out(movie: Movie) -> MovieOut:
    return MovieOut(
        id=movie.id,
        title=movie.title,
        overview=movie.overview,
        genres=movie.genres,
        release_year=movie.release_year,
        poster_path=movie.poster_path,
        poster_url=poster_url(movie.poster_path),
        popularity=movie.popularity,
    )


def _build_reasons(
    movie: Movie,
    profile: InterestProfile,
    content_score: float,
    cf_score: float,
    similar_users: list[tuple[int, float]],
) -> list[str]:
    reasons: list[str] = []
    if profile.extraction_method == "llm":
        reasons.append("Interests extracted with LLM structured parsing")
    if profile.similar_to:
        reasons.append("Similar taste to: " + ", ".join(profile.similar_to[:3]))
    if profile.genres:
        overlap = sorted(set(movie.genres.split(", ")).intersection(profile.genres))
        if overlap:
            reasons.append("Matching genres: " + ", ".join(overlap))
    if profile.moods:
        reasons.append("Mood fit: " + ", ".join(profile.moods))
    if content_score >= 0.45:
        reasons.append("Strong semantic match to your taste prompt")
    if cf_score > 0:
        reasons.append("High ALS collaborative filtering score from rating patterns")
    elif similar_users:
        reasons.append("ALS signal will grow as you rate more movies")
    if profile.keywords:
        matched = [word for word in profile.keywords if word in movie.overview.lower() or word in movie.title.lower()]
        if matched:
            reasons.append("Keyword overlap: " + ", ".join(matched[:3]))
    if not reasons:
        reasons.append("Popular pick aligned with your profile")
    return reasons


def recommend_for_user(db: Session, user: User, top_k: int = 10) -> RecommendationResponse:
    profile = extract_interests(user.taste_prompt or "")
    movies = db.query(Movie).all()
    if not movies:
        return RecommendationResponse(
            user_id=user.id,
            recommendations=[],
            interest_profile=profile,
            cf_weight=0.0,
            cf_method="als",
        )

    rated_ids = {
        rating.movie_id
        for rating in db.query(Rating).filter(Rating.user_id == user.id).all()
    }
    candidates = [movie for movie in movies if movie.id not in rated_ids]
    if not candidates:
        candidates = movies

    content = content_scores(profile.expanded_query, candidates)
    cf_map = cf_scores_for_user(db, user.id, [movie.id for movie in candidates])
    rating_count = count_user_ratings(db, user.id)
    cf_weight = min(0.5, rating_count * 0.08)
    content_weight = 1.0 - cf_weight
    similar_users = find_similar_users(db, user.id)

    items: list[RecommendationItem] = []
    for idx, movie in enumerate(candidates):
        content_score = float(content[idx])
        cf_score = cf_map.get(movie.id, 0.0)
        genre_score = _genre_boost(movie, profile)
        popularity_score = min(movie.popularity / 100.0, 1.0) if movie.popularity else 0.0
        penalty = _avoid_penalty(movie, profile)

        final_score = (
            content_weight * (0.75 * content_score + 0.25 * genre_score)
            + cf_weight * cf_score
            + 0.05 * popularity_score
            - penalty
        )
        items.append(
            RecommendationItem(
                movie=_movie_out(movie),
                final_score=round(final_score, 4),
                content_score=round(content_score, 4),
                cf_score=round(cf_score, 4),
                reasons=_build_reasons(movie, profile, content_score, cf_score, similar_users),
            )
        )

    items.sort(key=lambda item: item.final_score, reverse=True)
    return RecommendationResponse(
        user_id=user.id,
        recommendations=items[:top_k],
        interest_profile=profile,
        cf_weight=round(cf_weight, 2),
        cf_method="als",
    )
