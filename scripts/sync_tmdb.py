"""Sync popular movies from TMDB into the local database."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import SessionLocal, init_db
from app.services.catalog import sync_tmdb_catalog


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Sync TMDB catalog into RecSystem database.")
    parser.add_argument("--pages", type=int, default=5, help="Number of TMDB discover pages")
    args = parser.parse_args()

    init_db()
    db = SessionLocal()
    try:
        result = sync_tmdb_catalog(db, pages=args.pages)
        print(
            f"TMDB sync complete: inserted={result['inserted']} "
            f"updated={result['updated']} total={result['total_movies']}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
