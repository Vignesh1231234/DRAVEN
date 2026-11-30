"""Deep research pipeline: real retrieval, evidence extraction, cited synthesis.

Citations only reference URLs that were actually retrieved. Nothing is invented.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

from .inference.base import GenerationRequest
from .inference.manager import InferenceManager
from .tools.base import ToolContext
from .tools.registry import build_default_registry


@dataclass
class Source:
    url: str
    title: str
    snippet: str
    retrieved: bool = False


class ResearchEngine:
    def __init__(self, manager: InferenceManager | None = None) -> None:
        self.manager = manager or InferenceManager()
        self.registry = build_default_registry()

    async def run(self, query: str, max_sources: int = 5) -> dict[str, Any]:
        ctx = ToolContext(approved={"network.read"})
        search = self.registry.invoke("web_search", {"query": query}, ctx)
        if not search.ok:
            return {
                "query": query,
                "ok": False,
                "error": search.error or "Search failed",
                "note": "No sources retrieved; no report generated.",
            }

        sources: list[Source] = []
        try:
            raw = __import__("json").loads(search.output)
        except Exception:
            raw = []
        for item in raw[:max_sources]:
            sources.append(
                Source(
                    url=item.get("url", ""),
                    title=item.get("title", ""),
                    snippet=item.get("snippet", ""),
                )
            )

        evidence: list[dict[str, str]] = []
        for src in sources:
            if not src.url.startswith("http"):
                continue
            result = self.registry.invoke("web_fetch", {"url": src.url}, ctx)
            if result.ok:
                src.retrieved = True
                text = re.sub(r"\s+", " ", result.output)
                # Extract sentences containing query terms as evidence.
                terms = [t.lower() for t in query.split() if len(t) > 3]
                hits = [
                    s.strip()
                    for s in re.split(r"(?<=[.!?])\s+", text)
                    if any(t in s.lower() for t in terms)
                ][:3]
                evidence.append(
                    {
                        "url": src.url,
                        "title": src.title,
                        "excerpts": hits,
                        "credibility": self._credibility(src.url),
                    }
                )

        retrieved = [s for s in sources if s.retrieved]
        report = {
            "query": query,
            "ok": bool(evidence),
            "sources": [asdict(s) for s in sources],
            "evidence": evidence,
            "verified_facts": [e["excerpts"][0] for e in evidence if e["excerpts"]],
            "knowledge_gaps": (
                ["No pages were retrievable; answer cannot be evidence-backed."]
                if not evidence
                else ["Cross-source consensus was not automatically established; review evidence manually."]
            ),
        }

        if evidence and self.manager.preferred().name != "deterministic":
            bundle = "\n\n".join(
                f"[{i+1}] {e['title']} {e['url']}\n" + "\n".join(e["excerpts"])
                for i, e in enumerate(evidence)
            )
            prompt = (
                "Write a concise research report using ONLY the evidence below. "
                "Cite sources as [1], [2] etc. Do not add facts not present in the "
                "evidence. If evidence is insufficient, say so.\n\n" + bundle
            )
            report["synthesis"] = await self.manager.complete(
                GenerationRequest(
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                    max_tokens=1600,
                )
            )
        else:
            report["synthesis"] = (
                "No language model is available; an evidence dossier was produced "
                "instead of a narrative report. No claims were invented."
            )
        return report

    @staticmethod
    def _credibility(url: str) -> str:
        trusted = ("arxiv.org", "nature.com", "science.org", "nist.gov", "pubmed", "gov", "edu")
        if any(t in url for t in trusted):
            return "higher (established domain)"
        return "unverified (domain not on trusted list)"
