from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        extra="ignore",  # .env also has TEST_DATABASE_URL, which the app never uses
        hide_input_in_errors=True,  # error messages must not show passwords
    )

    database_url: str
    cors_origins: str
    api_host: str
    api_port: int
    # Signs the login tokens. repr=False keeps it out of printed settings.
    jwt_secret: str = Field(min_length=32, repr=False)
    # Without a key the app starts too, and the Ask page shows only the word search.
    gemini_api_key: SecretStr = SecretStr("")
    gemini_embedding_model: str = "gemini-embedding-2"
    gemini_answer_model: str = "gemini-3.5-flash-lite"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
