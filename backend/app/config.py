from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    database_url: str = "postgresql+psycopg://stackrx:change_me@db:5432/stackrx"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
