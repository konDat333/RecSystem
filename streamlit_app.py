import os

import requests
import streamlit as st

API_URL = os.getenv("RECSYSTEM_API_URL", "http://127.0.0.1:8000")


def api_get(path: str):
    response = requests.get(f"{API_URL}{path}", timeout=120)
    response.raise_for_status()
    return response.json()


def api_post(path: str, payload: dict | None = None, params: dict | None = None):
    response = requests.post(f"{API_URL}{path}", json=payload, params=params, timeout=120)
    response.raise_for_status()
    return response.json()


st.set_page_config(page_title="RecSystem", page_icon="🎬", layout="wide")

st.title("RecSystem")
st.caption("Hybrid movie recommender: LLM interests + embeddings + ALS collaborative filtering")

try:
    health = api_get("/api/health")
    badges = []
    badges.append("TMDB ✅" if health.get("tmdb_configured") == "True" else "TMDB ⚠️")
    badges.append("LLM ✅" if health.get("llm_configured") == "True" else "LLM rules fallback")
    badges.append(f"CF: {health.get('cf_method', 'als').upper()}")
    st.info(" | ".join(badges))
except requests.RequestException:
    st.error(f"API unavailable at {API_URL}. Start the backend first.")

with st.sidebar:
    st.header("Profile")
    username = st.text_input("Username", value="demo_user")
    taste_prompt = st.text_area(
        "Describe your taste",
        value="I love dark sci-fi with mind-bending twists and philosophical themes.",
        height=120,
    )
    if st.button("Create profile", use_container_width=True):
        try:
            user = api_post("/api/users", {"username": username, "taste_prompt": taste_prompt})
            st.session_state["user_id"] = user["id"]
            st.success(f"Created user #{user['id']}")
        except requests.HTTPError:
            st.warning("Username already exists. Try another name or demo users: alice, bob, carol.")

    user_id = st.number_input("User ID", min_value=1, step=1, value=st.session_state.get("user_id", 1))
    top_k = st.slider("Recommendations", min_value=3, max_value=15, value=8)

    st.divider()
    st.subheader("Catalog")
    if st.button("Sync TMDB catalog", use_container_width=True):
        try:
            result = api_post("/api/admin/sync-tmdb", params={"pages": 5})
            st.success(f"Catalog synced: {result['total_movies']} movies")
        except requests.HTTPError as exc:
            detail = exc.response.json().get("detail", str(exc)) if exc.response is not None else str(exc)
            st.error(detail)

try:
    interests = api_get(f"/api/users/{int(user_id)}/interests")
    recs = api_get(f"/api/users/{int(user_id)}/recommendations?top_k={top_k}")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.subheader("Extracted interests")
        method = interests.get("extraction_method", "rules")
        st.caption(f"Method: **{method}**")
        st.write("**Genres:**", ", ".join(interests.get("genres", [])) or "—")
        st.write("**Moods:**", ", ".join(interests.get("moods", [])) or "—")
        st.write("**Keywords:**", ", ".join(interests.get("keywords", [])) or "—")
        if interests.get("similar_to"):
            st.write("**Similar to:**", ", ".join(interests["similar_to"]))
        if interests.get("avoid_genres"):
            st.write("**Avoid:**", ", ".join(interests["avoid_genres"]))
    with col2:
        st.subheader("Hybrid ranker")
        st.metric("ALS weight", f"{recs['cf_weight']:.0%}")
        st.write(f"Method: **{recs.get('cf_method', 'als').upper()}**")
        st.caption("Rate more movies to increase ALS influence.")
    with col3:
        st.subheader("Tips")
        st.markdown(
            """
            - Demo users: `alice`, `bob`, `carol` (IDs 1–3)
            - Set `OPENAI_API_KEY` for LLM extraction
            - Set `TMDB_API_KEY` and sync catalog
            """
        )

    st.subheader("Recommendations")
    for item in recs["recommendations"]:
        movie = item["movie"]
        with st.container(border=True):
            poster_col, text_col, score_col = st.columns([1, 3, 1])
            with poster_col:
                if movie.get("poster_url"):
                    st.image(movie["poster_url"], use_container_width=True)
                else:
                    st.markdown("🎬")
            with text_col:
                year = f" ({movie['release_year']})" if movie.get("release_year") else ""
                st.markdown(f"### {movie['title']}{year}")
                st.write(movie.get("genres", ""))
                st.write(movie.get("overview", ""))
                st.caption(" · ".join(item.get("reasons", [])))
            with score_col:
                st.metric("Score", f"{item['final_score']:.2f}")
                st.write(f"Content {item['content_score']:.2f}")
                st.write(f"ALS {item['cf_score']:.2f}")
                rating = st.slider(
                    "Rate",
                    min_value=1.0,
                    max_value=5.0,
                    value=3.0,
                    step=0.5,
                    key=f"rating-{movie['id']}",
                )
                if st.button("Save", key=f"save-{movie['id']}"):
                    api_post(
                        "/api/ratings",
                        {"user_id": int(user_id), "movie_id": movie["id"], "score": rating},
                    )
                    st.success("Saved")
                    st.rerun()
except requests.RequestException as exc:
    st.error(f"Could not load recommendations: {exc}")
    st.code("uvicorn app.main:app --reload\npython scripts/seed_movies.py\nstreamlit run streamlit_app.py")
