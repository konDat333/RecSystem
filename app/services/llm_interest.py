from __future__ import annotations

import json
import re

from openai import OpenAI

from app.config import settings
from app.schemas import InterestProfile
from app.services.interest import extract_interests_rules

ALLOWED_GENRES = [
    "Action",
    "Sci-Fi",
    "Drama",
    "Comedy",
    "Horror",
    "Thriller",
    "Romance",
    "Fantasy",
    "Crime",
    "Animation",
    "War",
    "Mystery",
    "Adventure",
    "Documentary",
]

SYSTEM_PROMPT = """You extract structured movie taste profiles from natural language.
Return ONLY valid JSON with this schema:
{
  "genres": ["Action", "Sci-Fi"],
  "moods": ["dark", "thought-provoking"],
  "keywords": ["time travel", "twist ending"],
  "avoid_genres": ["Horror"],
  "similar_to": ["Inception", "Blade Runner"]
}
Use genre names from this list when possible: """ + ", ".join(ALLOWED_GENRES)


def _build_expanded_query(prompt: str, profile: dict) -> str:
    parts = [prompt.strip()]
    if profile.get("genres"):
        parts.append("genres: " + ", ".join(profile["genres"]))
    if profile.get("moods"):
        parts.append("mood: " + ", ".join(profile["moods"]))
    if profile.get("keywords"):
        parts.append("keywords: " + ", ".join(profile["keywords"]))
    if profile.get("similar_to"):
        parts.append("similar to: " + ", ".join(profile["similar_to"]))
    if profile.get("avoid_genres"):
        parts.append("avoid: " + ", ".join(profile["avoid_genres"]))
    return ". ".join(parts)


def _parse_json_content(content: str) -> dict:
    content = content.strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*", "", content)
        content = re.sub(r"\s*```$", "", content)
    return json.loads(content)


def extract_interests_llm(prompt: str) -> InterestProfile | None:
    if not settings.openai_api_key or not prompt.strip():
        return None

    client_kwargs: dict = {"api_key": settings.openai_api_key}
    if settings.openai_base_url:
        client_kwargs["base_url"] = settings.openai_base_url

    client = OpenAI(**client_kwargs)
    response = client.chat.completions.create(
        model=settings.openai_model,
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    payload = _parse_json_content(response.choices[0].message.content or "{}")
    return InterestProfile(
        raw_prompt=prompt,
        keywords=[str(item) for item in payload.get("keywords", [])][:10],
        genres=[str(item) for item in payload.get("genres", [])][:8],
        moods=[str(item) for item in payload.get("moods", [])][:6],
        avoid_genres=[str(item) for item in payload.get("avoid_genres", [])][:6],
        similar_to=[str(item) for item in payload.get("similar_to", [])][:6],
        expanded_query=_build_expanded_query(prompt, payload),
        extraction_method="llm",
    )


def extract_interests(prompt: str) -> InterestProfile:
    try:
        llm_profile = extract_interests_llm(prompt)
        if llm_profile is not None:
            return llm_profile
    except Exception:
        pass
    return extract_interests_rules(prompt)
