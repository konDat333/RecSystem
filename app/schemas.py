from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    taste_prompt: str = Field(min_length=5, max_length=2000)


class UserOut(BaseModel):
    id: int
    username: str
    taste_prompt: str | None

    model_config = {"from_attributes": True}


class MovieOut(BaseModel):
    id: int
    title: str
    overview: str
    genres: str
    release_year: int | None
    poster_path: str | None
    poster_url: str | None = None
    popularity: float

    model_config = {"from_attributes": True}


class RatingCreate(BaseModel):
    user_id: int
    movie_id: int
    score: float = Field(ge=1.0, le=5.0)


class RatingOut(BaseModel):
    id: int
    user_id: int
    movie_id: int
    score: float

    model_config = {"from_attributes": True}


class InterestProfile(BaseModel):
    raw_prompt: str
    keywords: list[str]
    genres: list[str]
    moods: list[str]
    avoid_genres: list[str] = Field(default_factory=list)
    similar_to: list[str] = Field(default_factory=list)
    expanded_query: str
    extraction_method: str = "rules"


class RecommendationItem(BaseModel):
    movie: MovieOut
    final_score: float
    content_score: float
    cf_score: float
    reasons: list[str]


class RecommendationResponse(BaseModel):
    user_id: int
    recommendations: list[RecommendationItem]
    interest_profile: InterestProfile
    cf_weight: float
    cf_method: str = "als"


class SyncResult(BaseModel):
    inserted: int
    updated: int
    total_movies: int
