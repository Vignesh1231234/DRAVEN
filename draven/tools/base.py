"""Tool contracts. Every tool declares its risk level and permission needs."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from ..config import config
from ..memory.store import MemoryStore


@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    risk: str = "low"  # low | medium | high
    permissions: list[str] = field(default_factory=list)


@dataclass
class ToolContext:
    session_id: str = "default"
    store: MemoryStore | None = None
    approved: set[str] = field(default_factory=set)

    def is_approved(self, permission: str) -> bool:
        return permission in self.approved


@dataclass
class ToolResult:
    ok: bool
    output: str
    error: str | None = None
    data: Any = None


class Tool(ABC):
    spec: ToolSpec

    @abstractmethod
    def run(self, args: dict[str, Any], ctx: ToolContext) -> ToolResult: ...

    def to_openai_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.spec.name,
                "description": self.spec.description,
                "parameters": self.spec.parameters,
            },
        }


def safe_path(rel: str) -> tuple[bool, str]:
    """Resolve a path and enforce the workspace boundary."""
    from pathlib import Path

    root = config.workspace.resolve()
    target = (root / rel).resolve()
    if target != root and root not in target.parents:
        return False, "Path escapes the DRAVEN workspace sandbox."
    return True, str(target)
