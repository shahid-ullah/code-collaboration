"""
Global settings and configuration for the Transfer Pricing Documentation Pipeline.
"""

import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # LLM Provider Settings
    AZURE_OPENAI_API_KEY: Optional[str] = None
    AZURE_OPENAI_ENDPOINT: Optional[str] = None
    AZURE_OPENAI_DEPLOYMENT: str = "gpt-4o-mini"
    AZURE_OPENAI_API_VERSION: str = "2024-10-21"
    
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    DEEPSEEK_API_KEY: Optional[str] = None
    
    # BitPulse Tracing
    BITPULSE_TRACING_API_KEY: Optional[str] = None
    BITPULSE_TRACEABLE_PROJECT: str = "transfer-pricing-pipeline"
    
    # Pipeline Settings
    LLM_TIMEOUT_SECONDS: int = 120
    MAX_RETRIES: int = 3
    ENABLE_TRACING: bool = True
    ENABLE_MEMORY: bool = True
    DEBUG_MODE: bool = False
    
    # Concurrency Settings
    MAX_CONCURRENT_AGENTS: int = 5
    MAX_CONCURRENT_TRANSACTIONS: int = 3
    
    # Document Settings
    FONT_NAME: str = "Times New Roman"
    FONT_SIZE: int = 11
    EUR_TO_USD: float = 1.08
    
    class Config:
        env_file = ".env"
        extra = "ignore"
    
    @property
    def BASE_DIR(self) -> Path:
        return Path(__file__).parent.parent
    
    @property
    def DATA_DIR(self) -> Path:
        path = self.BASE_DIR / "data" / "xlsx"
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def OUTPUT_DIR(self) -> Path:
        path = self.BASE_DIR / "output"
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def TEMPLATE_DIR(self) -> Path:
        path = self.BASE_DIR / "data" / "template"
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def INPUT_DIR(self) -> Path:
        path = self.BASE_DIR / "input"
        path.mkdir(parents=True, exist_ok=True)
        return path


# Global settings instance
settings = Settings()
