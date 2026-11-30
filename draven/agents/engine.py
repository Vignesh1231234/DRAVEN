"""Real agent execution loop with tool calling, verification and budgets."""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any, AsyncIterator

from ..config import config
from ..inference.base import GenerationRequest
from ..inference.manager import InferenceManager
from ..memory.store import MemoryStore
from ..tools.base import ToolContext
from ..tools.registry import ToolRegistry, build_default_registry
from ..verification import verify
from .divisions import Division, choose_division
from .permissions import PermissionPolicy


@dataclass
class AgentEvent:
    kind: str  # status | token | tool | tool_result | verification | approval | error
    content: str
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    text: str
    division: str
    tool_calls: list[dict] = field(default_factory=list)
    verified: bool = False
    backend: str = ""
    elapsed_ms: float = 0.0
    error: str | None = None


_TOOL_JSON = re.compile(r"\{[^{}]*\"tool_calls\"[^{}]*(?:\[.*?\])?[^{}]*\}", re.S)


def _extract_tool_calls(text: str) -> list[dict]:
    """Parse tool calls emitted by a model as a JSON object."""
    calls: list[dict] = []
    for match in re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S):
        try:
            data = json.loads(match.group(1))
        except Exception:
            continue
        if isinstance(data, dict) and "tool_calls" in data:
            calls.extend(data["tool_calls"])
    if not calls:
        stripped = text.strip()
        if stripped.startswith("{") and stripped.endswith("}"):
            try:
                data = json.loads(stripped)
                if isinstance(data, dict) and "tool_calls" in data:
                    calls.extend(data["tool_calls"])
            except Exception:
                pass
    valid = []
    for c in calls:
        if isinstance(c, dict) and c.get("name"):
            args = c.get("arguments", c.get("args", {}))
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    args = {}
            valid.append({"name": c["name"], "arguments": args or {}})
    return valid


class AgentEngine:
    def __init__(
        self,
        manager: InferenceManager | None = None,
        store: MemoryStore | None = None,
        registry: ToolRegistry | None = None,
    ) -> None:
        self.manager = manager or InferenceManager()
        self.store = store or MemoryStore()
        self.registry = registry or build_default_registry()
        self.policy = PermissionPolicy()

    async def run(
        self,
        user_text: str,
        session_id: str = "default",
        division: Division | None = None,
        history: list[dict[str, str]] | None = None,
        model: str = "auto",
        max_rounds: int | None = None,
    ) -> AsyncIterator[AgentEvent]:
        start = time.perf_counter()
        div = division or choose_division(user_text)
        rounds = max_rounds or config.max_tool_rounds
        yield AgentEvent("status", f"Division: {div.name}", {"division": div.id})

        # Explicit, honest direct tool invocation. Works with every backend,
        # including the deterministic core where model-driven tool calling is
        # not available. Syntax: /tool <name> {json arguments}
        direct = re.match(r"^\s*/tool\s+(\w+)\s*(.*)$", user_text, re.S)
        if direct:
            name, arg_text = direct.group(1), direct.group(2).strip()
            spec = next((s for s in self.registry.specs() if s.name == name), None)
            if spec is None:
                yield AgentEvent("error", f"Unknown tool: {name}", {"tool": name})
                return
            pending = self.policy.request(spec.permissions)
            if pending:
                yield AgentEvent(
                    "approval",
                    f"Approval required: {', '.join(pending)}",
                    {"permissions": pending, "tool": name},
                )
                return
            try:
                args = json.loads(arg_text) if arg_text else {}
            except Exception as exc:
                yield AgentEvent("error", f"Invalid JSON arguments: {exc}", {"tool": name})
                return
            yield AgentEvent("tool", f"Calling {name}", {"tool": name, "arguments": args})
            result = self.registry.invoke(
                name,
                args,
                ToolContext(session_id=session_id, store=self.store, approved=self.policy.approved),
            )
            yield AgentEvent(
                "tool_result", result.output or result.error or "", {"tool": name, "ok": result.ok}
            )
            answer = result.output if result.ok else f"Tool failed: {result.error}"
            if self.store:
                self.store.add_message(session_id, "user", user_text)
                self.store.add_message(session_id, "assistant", answer, {"backend": "direct-tool"})
            yield AgentEvent(
                "done",
                answer,
                {
                    "result": AgentResult(
                        text=answer, division=div.id, tool_calls=[{"name": name, "arguments": args, "ok": result.ok}],
                        verified=True, backend="direct-tool",
                        elapsed_ms=(time.perf_counter() - start) * 1000,
                    ).__dict__
                },
            )
            return

        recall = self.store.recall(user_text, limit=4) if self.store else []
        if recall:
            yield AgentEvent("status", f"Recalled {len(recall)} memory items", {"items": recall})

        system = div.system_prompt
        if recall:
            system += "\n\nRelevant stored context:\n" + "\n".join(
                f"- {r['title']}: {r['content'][:300]}" for r in recall
            )
        messages = list(history or [])
        messages.append({"role": "user", "content": user_text})
        allowed = set(div.tools)
        tool_calls_made: list[dict] = []
        final_text = ""
        backend_name = ""

        for round_no in range(rounds):
            schemas = [s for s in self.registry.schemas() if s["function"]["name"] in allowed]
            req = GenerationRequest(
                messages=messages,
                model=model,
                system=system,
                temperature=div.temperature,
                max_tokens=div.max_tokens,
                tools=schemas,
            )
            buf: list[str] = []
            async for chunk in self.manager.generate(req):
                if chunk.unavailable or chunk.error:
                    yield AgentEvent("error", chunk.error or "Backend unavailable", {"backend": chunk.backend})
                    break
                backend_name = chunk.backend
                if chunk.text:
                    buf.append(chunk.text)
                    yield AgentEvent("token", chunk.text, {"backend": chunk.backend})
            text = "".join(buf)
            calls = _extract_tool_calls(text)
            if not calls:
                final_text = text
                break

            # Real tool execution with approval checkpoints.
            for call in calls[:4]:
                name = call["name"]
                if name not in allowed:
                    yield AgentEvent("error", f"Tool '{name}' not allowed for {div.name}", {"tool": name})
                    continue
                spec = next((s for s in self.registry.specs() if s.name == name), None)
                pending = self.policy.request(spec.permissions if spec else [])
                if pending:
                    yield AgentEvent(
                        "approval",
                        f"Approval required: {', '.join(pending)}",
                        {"permissions": pending, "tool": name},
                    )
                    break
                ctx = ToolContext(
                    session_id=session_id,
                    store=self.store,
                    approved=self.policy.approved,
                )
                yield AgentEvent("tool", f"Calling {name}", {"tool": name, "arguments": call["arguments"]})
                result = self.registry.invoke(name, call["arguments"], ctx)
                tool_calls_made.append(
                    {"name": name, "arguments": call["arguments"], "ok": result.ok}
                )
                yield AgentEvent(
                    "tool_result",
                    (result.output or result.error or "")[:4000],
                    {"tool": name, "ok": result.ok},
                )
                messages.append(
                    {
                        "role": "user",
                        "content": f"Tool {name} result (ok={result.ok}):\n"
                        + (result.output or result.error or ""),
                    }
                )
            else:
                continue  # next reasoning round
            break  # approval pending: stop
        else:
            final_text = final_text or "Agent reached its tool-round budget without a final answer."

        verified = False
        if div.verification and final_text.strip():
            report = await verify(final_text, self.manager)
            verified = report.get("consistent", False)
            yield AgentEvent(
                "verification",
                f"Verification: {report.get('summary', 'unknown')}",
                report,
            )
            if report.get("improved_answer"):
                final_text = report["improved_answer"]

        if self.store:
            self.store.add_message(session_id, "user", user_text, {"division": div.id})
            self.store.add_message(session_id, "assistant", final_text, {"division": div.id, "backend": backend_name})

        yield AgentEvent(
            "done",
            final_text,
            {
                "result": AgentResult(
                    text=final_text,
                    division=div.id,
                    tool_calls=tool_calls_made,
                    verified=verified,
                    backend=backend_name,
                    elapsed_ms=(time.perf_counter() - start) * 1000,
                ).__dict__,
            },
        )
