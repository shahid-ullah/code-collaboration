"""
LLM Configuration Management for GraphBit Framework.
"""

import os
import sys
from enum import Enum
from typing import Optional
from graphbit import LlmConfig

from .settings import settings


class LLMProvider(Enum):
    """Supported LLM providers."""
    AZURE_OPENAI = "azure_openai"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    DEEPSEEK = "deepseek"
    OLLAMA = "ollama"


def get_llm_config(provider: Optional[LLMProvider] = None) -> LlmConfig:
    """
    Get LLM configuration based on available API keys or specified provider.
    
    Args:
        provider: Optional specific provider to use
        
    Returns:
        LlmConfig instance for GraphBit
    """
    # If specific provider requested
    if provider:
        return _get_provider_config(provider)
    
    # Auto-detect based on available keys
    if settings.AZURE_OPENAI_API_KEY and settings.AZURE_OPENAI_ENDPOINT:
        print(f" Using Azure OpenAI (deployment: {settings.AZURE_OPENAI_DEPLOYMENT})")
        return LlmConfig.azure_openai(
            api_key=settings.AZURE_OPENAI_API_KEY,
            deployment_name=settings.AZURE_OPENAI_DEPLOYMENT,
            endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_version=settings.AZURE_OPENAI_API_VERSION
        )
    
    if settings.OPENAI_API_KEY:
        print(" Using OpenAI")
        return LlmConfig.openai(
            api_key=settings.OPENAI_API_KEY,
            model="gpt-4o-mini"
        )
    
    if settings.ANTHROPIC_API_KEY:
        print(" Using Anthropic")
        return LlmConfig.anthropic(
            api_key=settings.ANTHROPIC_API_KEY,
            model="claude-sonnet-4-20250514"
        )
    
    if settings.DEEPSEEK_API_KEY:
        print(" Using DeepSeek")
        return LlmConfig.deepseek(
            api_key=settings.DEEPSEEK_API_KEY,
            model="deepseek-chat"
        )
    
    print("\n[ERROR] ERROR: No LLM API key found!")
    print("Set one of: AZURE_OPENAI_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY, DEEPSEEK_API_KEY")
    sys.exit(1)


def _get_provider_config(provider: LLMProvider) -> LlmConfig:
    """Get configuration for a specific provider."""
    if provider == LLMProvider.AZURE_OPENAI:
        if not settings.AZURE_OPENAI_API_KEY or not settings.AZURE_OPENAI_ENDPOINT:
            raise ValueError("Azure OpenAI credentials not configured")
        return LlmConfig.azure_openai(
            api_key=settings.AZURE_OPENAI_API_KEY,
            deployment_name=settings.AZURE_OPENAI_DEPLOYMENT,
            endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_version=settings.AZURE_OPENAI_API_VERSION
        )
    
    elif provider == LLMProvider.OPENAI:
        if not settings.OPENAI_API_KEY:
            raise ValueError("OpenAI API key not configured")
        return LlmConfig.openai(
            api_key=settings.OPENAI_API_KEY,
            model="gpt-4o-mini"
        )
    
    elif provider == LLMProvider.ANTHROPIC:
        if not settings.ANTHROPIC_API_KEY:
            raise ValueError("Anthropic API key not configured")
        return LlmConfig.anthropic(
            api_key=settings.ANTHROPIC_API_KEY,
            model="claude-sonnet-4-20250514"
        )
    
    elif provider == LLMProvider.DEEPSEEK:
        if not settings.DEEPSEEK_API_KEY:
            raise ValueError("DeepSeek API key not configured")
        return LlmConfig.deepseek(
            api_key=settings.DEEPSEEK_API_KEY,
            model="deepseek-chat"
        )
    
    elif provider == LLMProvider.OLLAMA:
        return LlmConfig.ollama(model="llama3.2")
    
    raise ValueError(f"Unknown provider: {provider}")
