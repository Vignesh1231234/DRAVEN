"""Inference manager: picks a real backend, streams, and reports availability."""
from __future__ import annotations

import asyncio
from typing import AsyncIterator

from .base import BackendInfo, GenerationChunk, GenerationRequest, InferenceBackend
from .deterministic import DeterministicBackend
from .llamacpp import LlamaCppBackend
from .ollama import OllamaBackend


class InferenceManager:
    def __init__(self) -> None:
        self.default_model: str = "auto"
        self.backends: list[InferenceBackend] = [
            LlamaCppBackend(),
            OllamaBackend(),
            DeterministicBackend(),
        ]

    def status(self) -> list[BackendInfo]:
        return [b.info() for b in self.backends]

    def preferred(self, model: str | None = None) -> InferenceBackend:
        if model is None:
            model = self.default_model
        if model != "auto":
            for backend in self.backends[:2]:
                if any(model == m or model in m for m in backend.list_models()):
                    return backend
        for backend in self.backends[:2]:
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
