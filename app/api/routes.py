from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Movie, Rating, User, get_db
from app.schemas import (
    MovieOut,
    RatingCreate,
    RatingOut,
    RecommendationResponse,
    SyncResult,
    UserCreate,
    UserOut,
)
from app.services.collaborative import invalidate_cf_model
from app.services.hybrid import recommend_for_user
from app.services.interest import extract_interests
from app.services.tmdb_client import poster_url
from app.services.catalog import sync_tmdb_catalog

router = APIRouter()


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


@router.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "tmdb_configured": str(bool(settings.tmdb_api_key)),
        "llm_configured": str(bool(settings.openai_api_key)),
        "cf_method": "als",
    }


@router.post("/users", response_model=UserOut)
def create_user(payload: UserCreate, db: Session = Depends(get_db)) -> User:
    existing = db.query(User).filter(User.username == payload.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")

    user = User(username=payload.username, taste_prompt=payload.taste_prompt)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/users/{user_id}/interests")
def get_user_interests(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return extract_interests(user.taste_prompt or "")


@router.get("/movies", response_model=list[MovieOut])
def list_movies(db: Session = Depends(get_db), limit: int = Query(default=100, le=500)) -> list[MovieOut]:
    movies = db.query(Movie).order_by(Movie.popularity.desc()).limit(limit).all()
    return [_movie_out(movie) for movie in movies]


@router.post("/ratings", response_model=RatingOut)
def create_rating(payload: RatingCreate, db: Session = Depends(get_db)) -> Rating:
    user = db.query(User).filter(User.id == payload.user_id).first()
    movie = db.query(Movie).filter(Movie.id == payload.movie_id).first()
    if not user or not movie:
        raise HTTPException(status_code=404, detail="User or movie not found")

    rating = db.query(Rating).filter(
        Rating.user_id == payload.user_id,
        Rating.movie_id == payload.movie_id,
    ).first()
    if rating:
        rating.score = payload.score
    else:
        rating = Rating(
            user_id=payload.user_id,
            movie_id=payload.movie_id,
            score=payload.score,
        )
        db.add(rating)

    db.commit()
    db.refresh(rating)
    invalidate_cf_model()
    return rating


@router.get("/users/{user_id}/recommendations", response_model=RecommendationResponse)
def get_recommendations(user_id: int, top_k: int = 10, db: Session = Depends(get_db)) -> RecommendationResponse:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return recommend_for_user(db, user, top_k=top_k)


@router.post("/admin/sync-tmdb", response_model=SyncResult)
def sync_tmdb(pages: int = Query(default=5, ge=1, le=20), db: Session = Depends(get_db)) -> SyncResult:
    if not settings.tmdb_api_key:
        raise HTTPException(status_code=400, detail="TMDB_API_KEY is not configured")
    try:
        result = sync_tmdb_catalog(db, pages=pages)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return SyncResult(**result)
