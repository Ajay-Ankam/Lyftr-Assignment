import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # 12-factor config
    DATABASE_URL: str = Field(default="sqlite:////data/app.db")
    LOG_LEVEL: str = Field(default="INFO")
    WEBHOOK_SECRET: str
    
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

# Global settings object
settings = Settings()