"""Answer verification pipeline: arithmetic re-checking + model critique.

Never claims verification it did not perform.
"""
from __future__ import annotations

import re
from typing import Any

from .inference.base import GenerationRequest
from .inference.manager import InferenceManager

_NUM = r"[-+]?\d[\d,]*\.?\d*"
_EQ_ASSIGN = re.compile(rf"=\s*({_NUM})")
_MATH_CHARS = re.compile(r"[0-9a-zA-Z_()+*/^\-. ]+")
_SEPARATOR = re.compile(r"[:;]|\bis\b|\bresult\b|\bequals\b|\bso\b", re.I)


def _check_arithmetic(text: str) -> list[dict[str, Any]]:
    from .inference.deterministic import safe_eval

    issues = []
    for m in _EQ_ASSIGN.finditer(text):
        left = text[: m.start()]
        segment = _SEPARATOR.split(left)[-1].strip()
        claimed = m.group(1).replace(",", "")
        try:
            value = float(claimed)
        except ValueError:
            continue
        # Find the longest math-only suffix that actually evaluates. This
        # avoids mistaking surrounding prose for part of the expression.
        for start in range(len(segment)):
            candidate = segment[start:].strip()
            if not _MATH_CHARS.fullmatch(candidate):
                continue
            try:
                actual = safe_eval(candidate)
            except Exception:
                continue
            if abs(actual - value) > max(1e-9, abs(actual) * 1e-6):
                issues.append(
                    {"expression": candidate, "claimed": value,
                     "computed": actual, "kind": "arithmetic_mismatch"}
                )
            break
    return issues


async def verify(
    answer: str,
    manager: InferenceManager,
    question: str | None = None,
) -> dict[str, Any]:
    issues = _check_arithmetic(answer)
    report: dict[str, Any] = {
        "consistent": len(issues) == 0,
        "issues": issues,
        "summary": "no arithmetic mismatches found" if not issues else f"{len(issues)} arithmetic mismatch(es)",
        "improved_answer": None,
        "method": ["deterministic arithmetic re-check"],
    }

    # If a real language model is available, run an independent critique pass.
    backend = manager.preferred()
    if backend.name != "deterministic":
        prompt = (
            "Critique the following answer for factual errors, contradictions and "
            "unsupported claims. Reply with JSON: "
            '{"consistent": bool, "issues": [str], "improved_answer": str|null}\n\n'
            f"Answer:\n{answer}"
        )
        try:
            import json

            critique = await manager.complete(
                GenerationRequest(
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1,
                    max_tokens=700,
                )
            )
            match = re.search(r"\{.*\}", critique, re.S)
            if match:
                data = json.loads(match.group(0))
                report["model_critique"] = data
                report["method"].append("independent model critique")
                if data.get("issues"):
                    report["issues"] += [{"kind": "model_critique", "detail": i} for i in data["issues"]]
                    report["consistent"] = False
                    report["summary"] += "; model critique raised issues"
                if data.get("improved_answer"):
                    report["improved_answer"] = data["improved_answer"]
        except Exception as exc:
            report["method"].append(f"model critique failed: {exc}")
    else:
        report["note"] = (
            "No language model loaded; only deterministic checks were possible. "
            "This is not a full factual verification."
        )
    return report
