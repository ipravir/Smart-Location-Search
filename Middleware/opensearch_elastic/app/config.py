from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    OPENSEARCH_HOST: str = "http://localhost:9200"
    OPENSEARCH_USERNAME: Optional[str] = "admin"
    OPENSEARCH_PASSWORD: Optional[str] =  "PASSWORD"
    OPENSEARCH_VERIFY_CERTS: bool = False
    OPENSEARCH_MAX_CONNECTIONS: int = 20

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()