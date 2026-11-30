"""Real Ollama HTTP backend with native streaming. Optional daemon required."""
from __future__ import annotations

import asyncio
import json
import time
from typing import AsyncIterator

import httpx

from ..config import config
from .base import BackendInfo, GenerationChunk, GenerationRequest, InferenceBackend


class OllamaBackend(InferenceBackend):
    name = "ollama"

    def info(self) -> BackendInfo:
        models = self.list_models()
        return BackendInfo(
            name=self.name,
            available=bool(models),
            description="Local inference through an Ollama daemon (optional).",
            models=models,
        )

    def list_models(self) -> list[str]:
        try:
            r = httpx.get(f"{config.ollama_url}/api/tags", timeout=2.5)
            r.raise_for_status()
            return [m["name"] for m in r.json().get("models", [])]
        except Exception:
            return []

    async def generate(self, req: GenerationRequest) -> AsyncIterator[GenerationChunk]:
        start = time.perf_counter()
        models = self.list_models()
        if not models:
            yield GenerationChunk(
                backend=self.name,
                model=req.model,
                done=True,
                unavailable=True,
                error="Ollama daemon is not running or has no models pulled.",
                elapsed_ms=(time.perf_counter() - start) * 1000,
            )
            return

        model = req.model if req.model in models else models[0]
        messages = list(req.messages)
        if req.system:
            messages.insert(0, {"role": "system", "content": req.system})
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": req.temperature,
                "top_p": req.top_p,
                "num_predict": req.max_tokens,
                "stop": req.stop or None,
            },
        }
        try:
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream(
                    "POST", f"{config.ollama_url}/api/chat", json=payload
                ) as response:
                    response.raise_for_status()
                    n = 0
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        data = json.loads(line)
                        piece = data.get("message", {}).get("content", "")
                        if piece:
                            n += 1
                            yield GenerationChunk(
                                text=piece,
                                model=model,
                                backend=self.name,
                                tokens=n,
                                elapsed_ms=(time.perf_counter() - start) * 1000,
                            )
                        if data.get("done"):
                            yield GenerationChunk(
                                model=model,
                                backend=self.name,
                                tokens=n,
                                elapsed_ms=(time.perf_counter() - start) * 1000,
                                done=True,
                            )
                            return
            yield GenerationChunk(
                model=model,
                backend=self.name,
                tokens=n,
                done=True,
                elapsed_ms=(time.perf_counter() - start) * 1000,
            )
        except Exception as exc:
            yield GenerationChunk(
                backend=self.name,
                model=model,
                error=f"Ollama request failed: {exc}",
                done=True,
                elapsed_ms=(time.perf_counter() - start) * 1000,
            )
