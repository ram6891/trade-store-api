from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./trade_store.db"
    app_name: str = "Trade Store API"

    model_config = SettingsConfigDict(env_prefix="TRADE_STORE_", extra="ignore")


settings = Settings()
