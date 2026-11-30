"""Inference manager: picks a real backend, streams, and reports availability."""
from __future__ import annotations

from typing import AsyncIterator

from .base import BackendInfo, GenerationChunk, GenerationRequest, InferenceBackend
from .cloud import CloudBackend
from .deterministic import DeterministicBackend
from .llama_cli import LlamaCliBackend
from .llamacpp import LlamaCppBackend
from .ollama import OllamaBackend


class InferenceManager:
    def __init__(self) -> None:
        self.default_model: str = "auto"
        self.backends: list[InferenceBackend] = [
            CloudBackend(),
            LlamaCliBackend(),
            LlamaCppBackend(),
            OllamaBackend(),
            DeterministicBackend(),
        ]

    def status(self) -> list[BackendInfo]:
        return [b.info() for b in self.backends]

    def preferred(self, model: str | None = None) -> InferenceBackend:
        if model is None:
            model = self.default_model
        candidates = self.backends[:-1]  # every real backend before deterministic
        if model != "auto":
            for backend in candidates:
                if any(model == m or model in m for m in backend.list_models()):
                    return backend
        for backend in candidates:
            if backend.info().available and backend.list_models():
                return backend
        return self.backends[-1]  # deterministic, always real and honest

    async def generate(self, req: GenerationRequest) -> AsyncIterator[GenerationChunk]:
        backend = self.preferred(req.model)
        async for chunk in backend.generate(req):
            yield chunk

    async def complete(self, req: GenerationRequest) -> str:
        """Non-streaming convenience for internal agent/verification calls."""
        parts: list[str] = []
        async for chunk in self.generate(req):
            if chunk.text:
                parts.append(chunk.text)
        return "".join(parts)
