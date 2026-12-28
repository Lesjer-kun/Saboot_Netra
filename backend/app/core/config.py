from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # A value in .env (or an environment variable) replaces the default below.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Saboot Netra"
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./forensic_evidence.db"
    storage_dir: str = "storage"


settings = Settings()
