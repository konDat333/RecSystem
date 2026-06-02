#!/bin/sh
set -e

python scripts/seed_movies.py

if [ -n "$TMDB_API_KEY" ]; then
  python scripts/sync_tmdb.py --pages "${TMDB_PAGES:-3}" || true
fi

case "$1" in
  api)
    exec uvicorn app.main:app --host 0.0.0.0 --port 8000
    ;;
  ui)
    exec streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port 8501
    ;;
  *)
    exec "$@"
    ;;
esac
