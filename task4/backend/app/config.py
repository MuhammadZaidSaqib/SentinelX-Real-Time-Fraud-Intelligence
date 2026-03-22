from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Fraud Detection API"
    debug: bool = False

    database_url: str = "postgresql://fraud:fraud@localhost:5432/fraud_db"

    jwt_secret: str = "change-me-in-production-use-openssl-rand-hex-32"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_topic_transactions: str = "transactions"
    kafka_consumer_group: str = "fraud-pipeline"

    models_dir: str = "models"
    data_dir: str = "data"

    # OpenAI-compatible AI insights (optional)
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"


@lru_cache
def get_settings() -> Settings:
    return Settings()
