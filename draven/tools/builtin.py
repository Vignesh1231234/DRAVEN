"""Real, sandboxed tools. No fake execution."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import httpx

from ..config import config
from ..inference.deterministic import safe_eval
from .base import Tool, ToolContext, ToolResult, ToolSpec, safe_path


class CalculatorTool(Tool):
    spec = ToolSpec(
        name="calculator",
        description="Evaluate a mathematical expression safely. Supports sqrt, log, sin, cos, pi, etc.",
        parameters={
            "type": "object",
            "properties": {"expression": {"type": "string"}},
            "required": ["expression"],
        },
    )

    def run(self, args, ctx):
        try:
            result = safe_eval(str(args["expression"]))
            return ToolResult(True, f"{result:.12g}", data={"value": result})
        except Exception as exc:
            return ToolResult(False, "", error=f"Calculation failed: {exc}")


class FileReadTool(Tool):
    spec = ToolSpec(
        name="read_file",
        description="Read a UTF-8 text file inside the DRAVEN workspace.",
        parameters={
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    )

    def run(self, args, ctx):
        ok, path = safe_path(str(args["path"]))
        if not ok:
            return ToolResult(False, "", error=path)
        p = Path(path)
        if not p.is_file():
            return ToolResult(False, "", error=f"File not found: {p}")
        try:
            return ToolResult(True, p.read_text(encoding="utf-8", errors="replace")[:100_000])
        except Exception as exc:
            return ToolResult(False, "", error=str(exc))


class FileWriteTool(Tool):
    spec = ToolSpec(
        name="write_file",
        description="Create or overwrite a text file inside the DRAVEN workspace.",
        parameters={
            "type": "object",
            "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"],
        },
        risk="medium",
        permissions=["file.write"],
    )

    def run(self, args, ctx):
        if not ctx.is_approved("file.write"):
            return ToolResult(False, "", error="Permission 'file.write' not approved.")
        ok, path = safe_path(str(args["path"]))
        if not ok:
            return ToolResult(False, "", error=path)
        p = Path(path)
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(str(args["content"]), encoding="utf-8")
            if ctx.store:
                ctx.store.audit("write_file", str(p))
            return ToolResult(True, f"Wrote {len(str(args['content']))} chars to {p}")
        except Exception as exc:
            return ToolResult(False, "", error=str(exc))


class ListFilesTool(Tool):
    spec = ToolSpec(
        name="list_files",
        description="List files in a directory inside the DRAVEN workspace.",
        parameters={
            "type": "object",
            "properties": {"path": {"type": "string", "default": "."}},
        },
    )

    def run(self, args, ctx):
        ok, path = safe_path(str(args.get("path", ".")))
        if not ok:
            return ToolResult(False, "", error=path)
        p = Path(path)
        if not p.is_dir():
            return ToolResult(False, "", error=f"Not a directory: {p}")
        items = [
            ("dir " if x.is_dir() else "file") + " " + x.name
            for x in sorted(p.iterdir())
        ][:500]
        return ToolResult(True, "\n".join(items) or "(empty)")


class TerminalTool(Tool):
    spec = ToolSpec(
        name="terminal",
        description="Execute a shell command inside the workspace with a timeout. Requires approval.",
        parameters={
            "type": "object",
            "properties": {
                "command": {"type": "string"},
                "timeout": {"type": "integer", "default": 30},
            },
            "required": ["command"],
        },
        risk="high",
        permissions=["terminal.execute"],
    )

    def run(self, args, ctx):
        if not ctx.is_approved("terminal.execute"):
            return ToolResult(False, "", error="Permission 'terminal.execute' not approved.")
        timeout = max(1, min(int(args.get("timeout", 30)), 120))
        try:
            proc = subprocess.run(
                str(args["command"]),
                shell=True,
                cwd=config.workspace,
                capture_output=True,
                text=True,
                timeout=timeout,
                errors="replace",
            )
            out = (proc.stdout or "") + (proc.stderr or "")
            if ctx.store:
                ctx.store.audit("terminal", str(args["command"])[:500])
            return ToolResult(
                proc.returncode == 0,
                out[:50_000],
                error=None if proc.returncode == 0 else f"exit code {proc.returncode}",
                data={"returncode": proc.returncode},
            )
        except subprocess.TimeoutExpired:
            return ToolResult(False, "", error=f"Command timed out after {timeout}s")
        except Exception as exc:
            return ToolResult(False, "", error=str(exc))


class PythonTool(Tool):
    spec = ToolSpec(
        name="python",
        description="Execute a short Python snippet in an isolated subprocess. Requires approval.",
        parameters={
            "type": "object",
            "properties": {
                "code": {"type": "string"},
                "timeout": {"type": "integer", "default": 20},
            },
            "required": ["code"],
        },
        risk="high",
        permissions=["python.execute"],
    )

    def run(self, args, ctx):
        if not ctx.is_approved("python.execute"):
            return ToolResult(False, "", error="Permission 'python.execute' not approved.")
        timeout = max(1, min(int(args.get("timeout", 20)), 60))
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", str(args["code"])],
                cwd=config.workspace,
                capture_output=True,
                text=True,
                timeout=timeout,
                errors="replace",
            )
            out = (proc.stdout or "") + (proc.stderr or "")
            if ctx.store:
                ctx.store.audit("python", str(args["code"])[:500])
            return ToolResult(
                proc.returncode == 0,
                out[:50_000],
                error=None if proc.returncode == 0 else f"exit code {proc.returncode}",
            )
        except subprocess.TimeoutExpired:
            return ToolResult(False, "", error=f"Timed out after {timeout}s")
        except Exception as exc:
            return ToolResult(False, "", error=str(exc))


class WebFetchTool(Tool):
    spec = ToolSpec(
        name="web_fetch",
        description="Fetch a URL and return its text. Network access requires approval.",
        parameters={
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
        risk="medium",
        permissions=["network.read"],
    )

    def run(self, args, ctx):
        if not ctx.is_approved("network.read"):
            return ToolResult(False, "", error="Permission 'network.read' not approved.")
        url = str(args["url"])
        if not url.startswith(("http://", "https://")):
            return ToolResult(False, "", error="Only http(s) URLs are allowed.")
        try:
            r = httpx.get(url, timeout=15, follow_redirects=True, headers={"User-Agent": "DRAVEN/0.1"})
            r.raise_for_status()
            text = r.text[:120_000]
            if ctx.store:
                ctx.store.audit("web_fetch", url)
            return ToolResult(True, text, data={"status": r.status_code, "url": str(r.url)})
        except Exception as exc:
            return ToolResult(False, "", error=f"Fetch failed: {exc}")


class WebSearchTool(Tool):
    spec = ToolSpec(
        name="web_search",
        description="Search the web via DuckDuckGo HTML and return result titles/URLs/snippets.",
        parameters={
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
        risk="medium",
        permissions=["network.read"],
    )

    def run(self, args, ctx):
        if not ctx.is_approved("network.read"):
            return ToolResult(False, "", error="Permission 'network.read' not approved.")
        try:
            from bs4 import BeautifulSoup  # optional

            html = httpx.get(
                "https://html.duckduckgo.com/html/",
                params={"q": str(args["query"])},
                timeout=15,
                headers={"User-Agent": "Mozilla/5.0 DRAVEN/0.1"},
            ).text
            soup = BeautifulSoup(html, "html.parser")
            results = []
            for r in soup.select(".result")[:8]:
                a = r.select_one(".result__a")
                s = r.select_one(".result__snippet")
                if a:
                    results.append(
                        {"title": a.get_text(" ", strip=True), "url": a.get("href", ""),
                         "snippet": s.get_text(" ", strip=True) if s else ""}
                    )
            if not results:
                return ToolResult(False, "", error="No results parsed (page layout may have changed).")
            if ctx.store:
                ctx.store.audit("web_search", str(args["query"]))
            return ToolResult(True, json.dumps(results, ensure_ascii=False, indent=2), data=results)
        except ImportError:
            return ToolResult(False, "", error="beautifulsoup4 is not installed.")
        except Exception as exc:
            return ToolResult(False, "", error=f"Search failed: {exc}")


class DocumentTool(Tool):
    spec = ToolSpec(
        name="read_document",
        description="Extract text from a PDF or text document in the workspace.",
        parameters={
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    )

    def run(self, args, ctx):
        ok, path = safe_path(str(args["path"]))
        if not ok:
            return ToolResult(False, "", error=path)
        p = Path(path)
        try:
            if p.suffix.lower() == ".pdf":
                import fitz  # type: ignore

                doc = fitz.open(p)
                text = "\n".join(page.get_text() for page in doc)
            else:
                text = p.read_text(encoding="utf-8", errors="replace")
            return ToolResult(True, text[:200_000])
        except Exception as exc:
            return ToolResult(False, "", error=f"Document read failed: {exc}")
