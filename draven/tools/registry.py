"""Tool registry with permission gating."""
from __future__ import annotations

from .base import Tool, ToolContext, ToolResult, ToolSpec
from .builtin import (
    CalculatorTool,
    DocumentTool,
    FileReadTool,
    FileWriteTool,
    ListFilesTool,
    PythonTool,
    TerminalTool,
    WebFetchTool,
    WebSearchTool,
)


class ToolRegistry:
    def __init__(self, tools: list[Tool] | None = None) -> None:
        self.tools: dict[str, Tool] = {}
        for tool in tools or []:
            self.register(tool)

    def register(self, tool: Tool) -> None:
        self.tools[tool.spec.name] = tool

    def specs(self) -> list[ToolSpec]:
        return [t.spec for t in self.tools.values()]

    def schemas(self) -> list[dict]:
        return [t.to_openai_schema() for t in self.tools.values()]

    def invoke(self, name: str, args: dict, ctx: ToolContext) -> ToolResult:
        tool = self.tools.get(name)
        if not tool:
            return ToolResult(False, "", error=f"Unknown tool: {name}")
        missing = [p for p in tool.spec.permissions if not ctx.is_approved(p)]
        if missing:
            return ToolResult(
                False, "", error=f"Approval required for: {', '.join(missing)}"
            )
        return tool.run(args, ctx)


def build_default_registry() -> ToolRegistry:
    return ToolRegistry(
        [
            CalculatorTool(),
            FileReadTool(),
            FileWriteTool(),
            ListFilesTool(),
            TerminalTool(),
            PythonTool(),
            WebFetchTool(),
            WebSearchTool(),
            DocumentTool(),
        ]
    )
