from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]


class ToolCall(BaseModel):
    id: str | None = None
    name: str
    arguments: dict[str, Any]


class LLMMessage(BaseModel):
    role: str  # system, user, assistant, tool
    content: str
    tool_calls: list[ToolCall] | None = None
    tool_call_id: str | None = None


class LLMResponse(BaseModel):
    content: str | None = None
    tool_calls: list[ToolCall] = Field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    model_name: str = ""
    provider_name: str = ""
    raw_response: dict[str, Any] | None = None


class BaseModelProvider(ABC):
    """Abstract base class for all LLM model providers."""

    def __init__(self, model_name: str, config: dict[str, Any] | None = None):
        self.model_name = model_name
        self.config = config or {}

    @abstractmethod
    async def generate(
        self,
        messages: list[LLMMessage],
        tools: list[ToolDefinition] | None = None,
        temperature: float = 0.2,
        max_tokens: int = 4096
    ) -> LLMResponse:
        """Generate a response or tool calls given a message history and tool definitions."""

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if the provider and configured model are currently reachable."""

    def calculate_cost(self, input_tokens: int, output_tokens: int, pricing: dict[str, float] | None = None) -> float:
        """Calculate estimated cost in USD."""
        if not pricing:
            return 0.0
        input_rate = pricing.get("input", pricing.get("input_cost_per_million", 0.0)) / 1_000_000.0
        output_rate = pricing.get("output", pricing.get("output_cost_per_million", 0.0)) / 1_000_000.0
        return round((input_tokens * input_rate) + (output_tokens * output_rate), 6)
