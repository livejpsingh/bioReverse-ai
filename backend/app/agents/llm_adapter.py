"""Model-independent LLM adapter interface for BioReverse AI agents.

The default adapter is strictly deterministic and never fabricates citations,
statistics, or clinical claims. External model adapters can implement BaseLLMAdapter.
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseLLMAdapter(ABC):
    """Abstract contract for pluggable language model backends."""

    model_name: str

    @abstractmethod
    def summarize_grounded(self, *, task: str, facts: dict[str, Any]) -> str:
        """Generate a concise summary strictly grounded in verified facts."""


class DeterministicLocalAdapter(BaseLLMAdapter):
    """Offline deterministic adapter that produces reproducible factual summaries."""

    model_name = "deterministic-local-v1"

    def summarize_grounded(self, *, task: str, facts: dict[str, Any]) -> str:
        parts = [f"{key}={value}" for key, value in facts.items()]
        return f"[{task}] " + "; ".join(parts)
