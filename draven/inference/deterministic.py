"""DRAVEN Deterministic Core — a REAL, non-LLM reasoning fallback.

This is deliberately not a language model and never pretends to be one. When
no GGUF model or Ollama daemon exists, it still performs genuinely useful,
verifiable work: safe arithmetic, unit conversion, base conversion, date/time
computation and structured calculation. For anything else it returns an
explicit capability notice so users know exactly why.
"""
from __future__ import annotations

import ast
import datetime as dt
import math
import operator
import re
import time
from typing import AsyncIterator

from .base import BackendInfo, GenerationChunk, GenerationRequest, InferenceBackend

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}
_FUNCS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "floor": math.floor,
    "ceil": math.ceil,
    "round": round,
    "gcd": math.gcd,
    "factorial": math.factorial,
    "pi": math.pi,
    "e": math.e,
}


def safe_eval(expr: str) -> float:
    """Evaluate a math expression using a restricted AST (no code execution)."""

    def _eval(node: ast.AST):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](_eval(node.operand))
        if isinstance(node, ast.Name) and node.id in _FUNCS:
            fn = _FUNCS[node.id]
            return fn() if isinstance(fn, float) else fn
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = _FUNCS.get(node.func.id)
            if callable(fn):
                return fn(*[_eval(a) for a in node.args])
        raise ValueError(f"Unsupported expression component: {ast.dump(node)}")

    # Users commonly type '^' for exponentiation; Python's AST treats it as XOR.
    expr = re.sub(r"(?<!\*)\^(?!\*)", "**", expr)
    tree = ast.parse(expr, mode="eval")
    return _eval(tree)


_UNITS = {
    "length": {
        "mm": 0.001, "millimeter": 0.001, "millimeters": 0.001,
        "cm": 0.01, "centimeter": 0.01, "centimeters": 0.01,
        "m": 1, "meter": 1, "meters": 1,
        "km": 1000, "kilometer": 1000, "kilometers": 1000,
        "in": 0.0254, "inch": 0.0254, "inches": 0.0254,
        "ft": 0.3048, "foot": 0.3048, "feet": 0.3048,
        "mi": 1609.344, "mile": 1609.344, "miles": 1609.344,
    },
    "mass": {
        "mg": 1e-6, "g": 0.001, "gram": 0.001, "grams": 0.001,
        "kg": 1, "kilogram": 1, "kilograms": 1,
        "t": 1000, "oz": 0.0283495, "lb": 0.453592, "pound": 0.453592, "pounds": 0.453592,
    },
    "time": {
        "s": 1, "sec": 1, "second": 1, "seconds": 1,
        "min": 60, "minute": 60, "minutes": 60,
        "h": 3600, "hour": 3600, "hours": 3600,
        "d": 86400, "day": 86400, "days": 86400,
        "week": 604800, "weeks": 604800,
    },
}


class DeterministicBackend(InferenceBackend):
    name = "deterministic"

    def info(self) -> BackendInfo:
        return BackendInfo(
            name=self.name,
            available=True,
            description=(
                "Non-LLM verifiable computation core (math, units, bases, dates). "
                "Always available; explicitly identifies tasks it cannot perform."
            ),
        )

    def list_models(self) -> list[str]:
        return ["draven-deterministic-core"]

    def _answer(self, text: str) -> str:
        q = text.strip()
        low = q.lower().rstrip("?.")

        m = re.fullmatch(r"convert\s+([\d.]+)\s*([a-z]+)\s+(?:to|in)\s+([a-z]+)", low)
        if m:
            value, src, dst = float(m.group(1)), m.group(2), m.group(3)
            for group in _UNITS.values():
                if src in group and dst in group:
                    result = value * group[src] / group[dst]
                    return f"{value} {src} = {result:.10g} {dst} (exact unit conversion)."
            return f"Unknown or incompatible units: {src} -> {dst}."

        m = re.search(
            r"(?:what is|compute|calculate|evaluate|solve)\s+(.+?)(?:\?|$)",
            low,
        )
        if m:
            expr = m.group(1).strip()
            try:
                result = safe_eval(expr)
                return f"{expr} = {result:.12g}"
            except Exception:
                pass

        if low in {"current time", "time", "what time is it"}:
            return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S %Z").strip()
        if low in {"current date", "date", "what date is it"}:
            return dt.date.today().isoformat()

        m = re.fullmatch(r"(\d+)\s+in\s+base\s+(\d+)", low)
        if m:
            n, base = int(m.group(1)), int(m.group(2))
            digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            if 2 <= base <= 36:
                out = ""
                while n:
                    out = digits[n % base] + out
                    n //= base
                return f"= {out or '0'} (base {base})."

        # Anything outside verifiable computation is reported honestly, but
        # conversationally rather than as a raw error.
        greeting = re.fullmatch(r"(hi|hello|hey|yo|good morning|good evening)", low)
        if greeting:
            return (
                "Hello. I'm DRAVEN's deterministic core. A language model is not "
                "available in this session, so I can't chat freely - but I can do "
                "real, verifiable work: arithmetic (e.g. 'calculate 2^10 + sqrt(81)'), "
                "unit conversions ('convert 10 km to miles'), base conversions and "
                "date/time queries. I can also run tools via '/tool <name> {json}'. "
                "I won't pretend to be a language model when one isn't loaded."
            )
        return (
            "[DRAVEN Deterministic Core] No language model is loaded, so I cannot "
            "reliably answer this. This core only performs verifiable computation "
            "(arithmetic, unit conversion, base conversion, date/time). "
            "Install a GGUF model in models/ or start Ollama to enable general "
            "language intelligence. I will not fabricate an answer."
        )

    async def generate(self, req: GenerationRequest) -> AsyncIterator[GenerationChunk]:
        start = time.perf_counter()
        text = req.messages[-1].get("content", "") if req.messages else ""
        answer = self._answer(text)
        # Stream in small real chunks so the UI behaves identically to LLM backends.
        words = answer.split(" ")
        emitted = 0
        for i, word in enumerate(words):
            emitted += 1
            piece = word if i == len(words) - 1 else word + " "
            yield GenerationChunk(
                text=piece,
                model=self.name,
                backend=self.name,
                tokens=emitted,
                elapsed_ms=(time.perf_counter() - start) * 1000,
                done=False,
            )
        yield GenerationChunk(
            model=self.name,
            backend=self.name,
            tokens=emitted,
            elapsed_ms=(time.perf_counter() - start) * 1000,
            done=True,
        )
