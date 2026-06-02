"""Seed local database with a curated movie catalog for offline MVP demo."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import Movie, Rating, SessionLocal, User, init_db

SAMPLE_MOVIES = [
    {
        "title": "Inception",
        "overview": "A thief steals secrets through dream-sharing technology and is offered a chance at redemption.",
        "genres": "Sci-Fi, Action, Thriller",
        "release_year": 2010,
        "popularity": 85.0,
    },
    {
        "title": "The Matrix",
        "overview": "A computer hacker learns about the true nature of reality and his role in the war against machines.",
        "genres": "Sci-Fi, Action",
        "release_year": 1999,
        "popularity": 90.0,
    },
    {
        "title": "Interstellar",
        "overview": "Explorers travel through a wormhole in space to ensure humanity's survival.",
        "genres": "Sci-Fi, Drama",
        "release_year": 2014,
        "popularity": 88.0,
    },
    {
        "title": "Blade Runner 2049",
        "overview": "A young blade runner discovers a secret that could plunge society into chaos.",
        "genres": "Sci-Fi, Mystery, Drama",
        "release_year": 2017,
        "popularity": 78.0,
    },
    {
        "title": "The Dark Knight",
        "overview": "Batman faces the Joker, a criminal mastermind who creates chaos in Gotham.",
        "genres": "Action, Crime, Drama",
        "release_year": 2008,
        "popularity": 92.0,
    },
    {
        "title": "Se7en",
        "overview": "Two detectives hunt a serial killer who uses the seven deadly sins as motives.",
        "genres": "Crime, Mystery, Thriller",
        "release_year": 1995,
        "popularity": 80.0,
    },
    {
        "title": "Fight Club",
        "overview": "An insomniac office worker forms an underground fight club with a soap salesman.",
        "genres": "Drama, Thriller",
        "release_year": 1999,
        "popularity": 84.0,
    },
    {
        "title": "The Shawshank Redemption",
        "overview": "Two imprisoned men bond over years, finding solace and eventual redemption.",
        "genres": "Drama",
        "release_year": 1994,
        "popularity": 95.0,
    },
    {
        "title": "La La Land",
        "overview": "A jazz musician and an aspiring actress fall in love while pursuing their dreams in Los Angeles.",
        "genres": "Romance, Drama, Comedy",
        "release_year": 2016,
        "popularity": 76.0,
    },
    {
        "title": "Her",
        "overview": "A lonely writer develops an unlikely relationship with an operating system designed to meet every need.",
        "genres": "Romance, Drama, Sci-Fi",
        "release_year": 2013,
        "popularity": 70.0,
    },
    {
        "title": "Spirited Away",
        "overview": "A girl enters a world ruled by gods and witches where humans are changed into beasts.",
        "genres": "Animation, Fantasy",
        "release_year": 2001,
        "popularity": 82.0,
    },
    {
        "title": "Toy Story",
        "overview": "A cowboy doll is threatened when a new spaceman figure supplants him as top toy.",
        "genres": "Animation, Comedy",
        "release_year": 1995,
        "popularity": 79.0,
    },
    {
        "title": "Get Out",
        "overview": "A young African-American visits his white girlfriend's parents for the weekend.",
        "genres": "Horror, Mystery, Thriller",
        "release_year": 2017,
        "popularity": 77.0,
    },
    {
        "title": "The Conjuring",
        "overview": "Paranormal investigators work to help a family terrorized by a dark presence.",
        "genres": "Horror, Mystery",
        "release_year": 2013,
        "popularity": 74.0,
    },
    {
        "title": "Mad Max: Fury Road",
        "overview": "In a post-apocalyptic wasteland, a woman rebels against a tyrannical ruler.",
        "genres": "Action, Sci-Fi",
        "release_year": 2015,
        "popularity": 86.0,
    },
    {
        "title": "Arrival",
        "overview": "A linguist works with the military to communicate with alien lifeforms after twelve spacecraft arrive.",
        "genres": "Sci-Fi, Drama, Mystery",
        "release_year": 2016,
        "popularity": 81.0,
    },
    {
        "title": "The Grand Budapest Hotel",
        "overview": "The adventures of a legendary concierge and his protégé at a famous European hotel.",
        "genres": "Comedy, Drama",
        "release_year": 2014,
        "popularity": 73.0,
    },
    {
        "title": "Whiplash",
        "overview": "A promising young drummer enrolls at a cut-throat music conservatory.",
        "genres": "Drama",
        "release_year": 2014,
        "popularity": 75.0,
    },
    {
        "title": "Parasite",
        "overview": "Greed and class discrimination threaten the newly formed symbiotic relationship between two families.",
        "genres": "Drama, Thriller",
        "release_year": 2019,
        "popularity": 87.0,
    },
    {
        "title": "Knives Out",
        "overview": "A detective investigates the death of a patriarch of an eccentric, combative family.",
        "genres": "Mystery, Comedy, Crime",
        "release_year": 2019,
        "popularity": 80.0,
    },
    {
        "title": "Dune",
        "overview": "A noble family becomes embroiled in a war for control over the desert planet Arrakis.",
        "genres": "Sci-Fi, Adventure, Drama",
        "release_year": 2021,
        "popularity": 83.0,
    },
    {
        "title": "Everything Everywhere All at Once",
        "overview": "An aging Chinese immigrant is swept up in an insane adventure across the multiverse.",
        "genres": "Sci-Fi, Comedy, Drama",
        "release_year": 2022,
        "popularity": 89.0,
    },
    {
        "title": "The Notebook",
        "overview": "A poor yet passionate young man falls in love with a rich young woman.",
        "genres": "Romance, Drama",
        "release_year": 2004,
        "popularity": 72.0,
    },
    {
        "title": "Saving Private Ryan",
        "overview": "Following the Normandy Landings, a group of soldiers go behind enemy lines.",
        "genres": "War, Drama, Action",
        "release_year": 1998,
        "popularity": 85.0,
    },
    {
        "title": "Joker",
        "overview": "During the 1980s, a failed comedian is driven insane and turns to a life of crime.",
        "genres": "Crime, Drama, Thriller",
        "release_year": 2019,
        "popularity": 88.0,
    },
]

DEMO_USERS = [
    {
        "username": "alice",
        "taste_prompt": "I love dark sci-fi with mind-bending twists and philosophical themes.",
        "ratings": {"Inception": 5, "Blade Runner 2049": 5, "Arrival": 4, "The Matrix": 5, "La La Land": 2},
    },
    {
        "username": "bob",
        "taste_prompt": "Give me intense thrillers, crime stories, and unexpected endings.",
        "ratings": {"Se7en": 5, "Fight Club": 4, "Knives Out": 5, "Parasite": 4, "The Conjuring": 2},
    },
    {
        "username": "carol",
        "taste_prompt": "Warm romantic dramas and feel-good stories with emotional depth.",
        "ratings": {"Her": 5, "La La Land": 5, "The Notebook": 4, "Whiplash": 3, "Mad Max: Fury Road": 2},
    },
]


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.query(Movie).count() > 0:
            print("Database already seeded.")
            return

        title_to_id: dict[str, int] = {}
        for item in SAMPLE_MOVIES:
            movie = Movie(**item)
            db.add(movie)
            db.flush()
            title_to_id[movie.title] = movie.id

        for demo_user in DEMO_USERS:
            user = User(username=demo_user["username"], taste_prompt=demo_user["taste_prompt"])
            db.add(user)
            db.flush()
            for title, score in demo_user["ratings"].items():
                db.add(Rating(user_id=user.id, movie_id=title_to_id[title], score=score))

        db.commit()
        print(f"Seeded {len(SAMPLE_MOVIES)} movies and {len(DEMO_USERS)} demo users.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
