from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    vela_mcp_url: str = "https://vela-h2si.onrender.com/mcp"
    vela_agent_token: str = "demo_agent_token"
    frontend_origin: str = "http://localhost:3000"
    google_api_key: str | None = None
    gemini_model: str = "gemma-4-31b-it"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
