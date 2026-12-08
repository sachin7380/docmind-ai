from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/.env, found no matter which folder the app is started from
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"

# Size of Gemini embedding vectors. Must match the DB column (see migrations).
# Kept under pgvector's 2000-dimension index limit so searches can use an index.
EMBEDDING_DIM = 768


class Settings(BaseSettings):
    app_name: str = "DocMind AI"
    app_version: str = "1.0.0"
    GEMINI_API_KEY: str
    debug: bool = False
    database_url: str
    # Comma-separated list of frontend origins allowed to call the API
    cors_origins: str = "*"

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8"
    )


settings = Settings()
