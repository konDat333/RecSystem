from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    tmdb_api_key: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = ""
    database_url: str = "sqlite:///./recsystem.db"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    als_factors: int = 32
    als_iterations: int = 20


settings = Settings()
