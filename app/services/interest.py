import re

from app.schemas import InterestProfile

GENRE_PATTERNS: dict[str, list[str]] = {
    "Action": ["action", "боевик", "экшен", "погони", "драки"],
    "Sci-Fi": ["sci-fi", "scifi", "science fiction", "научн", "космос", "space", "future", "будущ"],
    "Drama": ["drama", "дrama", "драма", "эмоци", "character study"],
    "Comedy": ["comedy", "комед", "funny", "юмор", "смешн"],
    "Horror": ["horror", "ужас", "страш", "slasher"],
    "Thriller": ["thriller", "триллер", "suspense", "напряж"],
    "Romance": ["romance", "романт", "love story", "любов"],
    "Fantasy": ["fantasy", "фэнтез", "magic", "магия", "wizard"],
    "Crime": ["crime", "криминал", "detective", "детектив", "noir"],
    "Animation": ["animation", "анимац", "cartoon", "мульт"],
    "War": ["war", "войн", "military"],
    "Mystery": ["mystery", "загад", "twist", "неожидан", "plot twist"],
}

MOOD_PATTERNS: dict[str, list[str]] = {
    "dark": ["dark", "мрач", "bleak", "grim", "noir"],
    "uplifting": ["uplifting", "вдохнов", "feel-good", "heartwarming", "тепл"],
    "intense": ["intense", "интенс", "gripping", "напряж"],
    "thought-provoking": ["thought", "философ", "deep", "смысл", "mind-bending"],
    "fun": ["fun", "легк", "entertaining", "развлек"],
}

AVOID_PATTERNS: dict[str, list[str]] = {
    "Horror": ["no horror", "without horror", "не люблю ужас", "без ужас"],
    "Romance": ["no romance", "without romance", "без романт"],
    "Comedy": ["no comedy", "without comedy", "без комед"],
}

STOPWORDS = {
    "the",
    "and",
    "with",
    "that",
    "this",
    "like",
    "love",
    "movies",
    "movie",
    "film",
    "films",
    "хочу",
    "люблю",
    "фильм",
    "фильмы",
    "очень",
    "что",
    "как",
    "про",
}


def _match_labels(text: str, mapping: dict[str, list[str]]) -> list[str]:
    lowered = text.lower()
    matched: list[str] = []
    for label, patterns in mapping.items():
        if any(pattern in lowered for pattern in patterns):
            matched.append(label)
    return matched


def _extract_keywords(text: str, limit: int = 8) -> list[str]:
    tokens = re.findall(r"[a-zA-Zа-яА-ЯёЁ0-9']+", text.lower())
    keywords: list[str] = []
    for token in tokens:
        if len(token) < 3 or token in STOPWORDS:
            continue
        if token not in keywords:
            keywords.append(token)
        if len(keywords) >= limit:
            break
    return keywords


def extract_interests_rules(prompt: str) -> InterestProfile:
    genres = _match_labels(prompt, GENRE_PATTERNS)
    moods = _match_labels(prompt, MOOD_PATTERNS)
    avoid_genres = _match_labels(prompt, AVOID_PATTERNS)
    keywords = _extract_keywords(prompt)

    parts = [prompt.strip()]
    if genres:
        parts.append("genres: " + ", ".join(genres))
    if moods:
        parts.append("mood: " + ", ".join(moods))
    if keywords:
        parts.append("keywords: " + ", ".join(keywords))
    if avoid_genres:
        parts.append("avoid: " + ", ".join(avoid_genres))

    return InterestProfile(
        raw_prompt=prompt,
        keywords=keywords,
        genres=genres,
        moods=moods,
        avoid_genres=avoid_genres,
        similar_to=[],
        expanded_query=". ".join(parts),
        extraction_method="rules",
    )


from app.services.llm_interest import extract_interests  # noqa: E402,F401
