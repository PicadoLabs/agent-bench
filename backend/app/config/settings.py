from typing import Optional, Dict
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """Global configuration settings for AgentBench.

    Each field is read from the environment variable of the same name
    in upper case (for example ``model_provider`` from ``MODEL_PROVIDER``),
    as pydantic-settings matches field names case-insensitively.
    """
    
    # Core Model Settings
    model_provider: str = Field(default="ollama")
    model_name: str = Field(default="qwen2.5-coder")
    ollama_base_url: str = Field(default="http://localhost:11434")
    
    # External API Keys (Optional)
    openai_api_key: Optional[str] = Field(default=None)
    anthropic_api_key: Optional[str] = Field(default=None)
    gemini_api_key: Optional[str] = Field(default=None)
    custom_api_base: Optional[str] = Field(default=None)
    custom_api_key: Optional[str] = Field(default=None)
    
    # Persistence
    database_url: str = Field(default="sqlite:///./agentbench.db")
    
    # Sandboxing & Execution
    sandbox_runtime: str = Field(default="local")  # 'docker' or 'local'
    docker_image: str = Field(default="python:3.11-slim")
    docker_memory_limit: str = Field(default="2g", min_length=1)
    docker_cpu_quota: float = Field(
        default=1.0,
        ge=1e-9,
        allow_inf_nan=False,
    )
    default_timeout_seconds: int = Field(default=120)
    max_agent_steps: int = Field(default=20)
    max_retries: int = Field(default=3)
    
    # Server & API
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=8000)
    log_level: str = Field(default="INFO")
    debug: bool = Field(default=False)
    
    # Benchmarks & Repositories Path
    benchmarks_dir: str = Field(default="./benchmarks")
    workspaces_dir: str = Field(default="./sandbox_workspaces")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


# Pricing metadata per 1M tokens (Configurable, not hardcoded into business logic)
PROVIDER_PRICING: Dict[str, Dict[str, float | Dict[str, float]]] = {
    "ollama": {
        "input_cost_per_million": 0.0,
        "output_cost_per_million": 0.0,
    },
    "mock": {
        "input_cost_per_million": 0.0,
        "output_cost_per_million": 0.0,
    },
    "openai": {
        "gpt-4o": {"input": 5.00, "output": 15.00},
        "gpt-4o-mini": {"input": 0.15, "output": 0.60},
        "default": {"input": 2.50, "output": 10.00}
    },
    "anthropic": {
        "claude-3-5-sonnet": {"input": 3.00, "output": 15.00},
        "claude-3-haiku": {"input": 0.25, "output": 1.25},
        "default": {"input": 3.00, "output": 15.00}
    },
    "gemini": {
        "gemini-1.5-pro": {"input": 3.50, "output": 10.50},
        "gemini-1.5-flash": {"input": 0.35, "output": 1.05},
        "default": {"input": 0.50, "output": 1.50}
    }
}


def get_settings() -> Settings:
    return Settings()
