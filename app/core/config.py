"""
NexusAI Configuration - Enterprise-grade settings management
"""
import os
from os.path import join, dirname
from dotenv import load_dotenv
from pydantic_settings import BaseSettings
from functools import lru_cache

# Load .env
dotenv_path = join(dirname(dirname(dirname(__file__))), '.env')
load_dotenv(dotenv_path)


class Settings(BaseSettings):
    # App
    APP_NAME: str = "NexusAI"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "nexusai-secret-key-change-in-production")

    # Database
    SQLITE_DB_PATH: str = os.environ.get("SQLITE_DB_PATH", "chatdb.sqlite")

    # OpenAI Settings
    OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.environ.get("OPENAI_MODEL", "gpt-4o")

    # LangSmith Observability
    LANGCHAIN_TRACING_V2: str = os.environ.get("LANGCHAIN_TRACING_V2", "false")
    LANGCHAIN_ENDPOINT: str = os.environ.get("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")
    LANGCHAIN_API_KEY: str = os.environ.get("LANGCHAIN_API_KEY", "")
    LANGCHAIN_PROJECT: str = os.environ.get("LANGCHAIN_PROJECT", "NexusAI")

    # Cost Tracking (USD per 1M tokens)
    INPUT_COST_1M: float = 0.10  # Example for Gemini Flash
    OUTPUT_COST_1M: float = 0.30

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 30
    MAX_MESSAGE_LENGTH: int = 10000
    MAX_CONVERSATIONS_PER_USER: int = 100

    @property
    def DATABASE_URL(self) -> str:
        return f"sqlite:///{self.SQLITE_DB_PATH}"

    @property
    def ASYNC_DATABASE_URL(self) -> str:
        return f"sqlite+aiosqlite:///{self.SQLITE_DB_PATH}"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    
    # Set LangChain environment variables globally if API key is provided
    if settings.LANGCHAIN_API_KEY:
        os.environ["LANGCHAIN_TRACING_V2"] = settings.LANGCHAIN_TRACING_V2
        os.environ["LANGCHAIN_ENDPOINT"] = settings.LANGCHAIN_ENDPOINT
        os.environ["LANGCHAIN_API_KEY"] = settings.LANGCHAIN_API_KEY
        os.environ["LANGCHAIN_PROJECT"] = settings.LANGCHAIN_PROJECT
        
    return settings
