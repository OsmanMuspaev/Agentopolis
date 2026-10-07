from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Agentopolis"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000

    database_url: str = "sqlite+aiosqlite:///./data/agentopolis.db"
    redis_url: str = "redis://localhost:6379/0"

    llm_enabled: bool = True
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "qwen2.5:1.5b"
    llm_api_key: str = "ollama"
    llm_timeout: float = 10.0
    llm_temperature: float = 0.5

    world_width: int = 100
    world_height: int = 100
    tile_size: int = 32
    max_agents: int = 50
    tick_interval: float = 1.0
    save_every_ticks: int = 5

    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
