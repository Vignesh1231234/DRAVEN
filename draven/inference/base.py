"""Backend-agnostic inference interfaces."""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator


@dataclass
class GenerationRequest:
    messages: list[dict[str, str]]
    model: str = "auto"
    temperature: float = 0.7
    top_p: float = 0.9
    max_tokens: int = 1024
    stop: list[str] = field(default_factory=list)
    tools: list[dict[str, Any]] = field(default_factory=list)
    system: str | None = None


@dataclass
class GenerationChunk:
    text: str = ""
    model: str = ""
    backend: str = ""
    tokens: int = 0
    elapsed_ms: float = 0.0
    done: bool = False
    error: str | None = None
    # Set when the backend cannot fulfill the request (no model, no daemon).
    unavailable: bool = False


@dataclass
class BackendInfo:
    name: str
    available: bool
    description: str
    models: list[str] = field(default_factory=list)
    latency_ms: float | None = None


class InferenceBackend(ABC):
    name = "base"

    @abstractmethod
    def info(self) -> BackendInfo: ...

    @abstractmethod
    def list_models(self) -> list[str]: ...

    @abstractmethod
    def generate(self, req: GenerationRequest) -> AsyncIterator[GenerationChunk]:
        """Yield streaming chunks. Must never fabricate output."""
        ...

    def health(self) -> bool:
        return self.info().available
