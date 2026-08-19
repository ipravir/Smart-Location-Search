import os
import json
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    APP_NAME: str = "SAP BTP MCP Server"
    ENVIRONMENT: str = Field(default="production", alias="ENV")
    
    # BTP Destinations
    SAP_ODATA_DESTINATION: str = Field(default="OData_Gateway")
    OLLAMA_DESTINATION: str = Field(default="ollama-mcp")

    HTTP_TIMEOUT_SECONDS: float = 30.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

settings = Settings()