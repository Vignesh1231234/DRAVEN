"""DRAVEN HTTP/SSE API — the bridge between the cognitive engine and UI."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from .agents import DIVISIONS, AgentEngine
from .artifacts import ArtifactEngine
from .config import config
from .hardware import detect_hardware
from .inference.manager import InferenceManager
from .memory import KnowledgeGraph, MemoryStore
from .research import ResearchEngine
from .router import route
from .verification import verify

app = FastAPI(title="DRAVEN", version="0.1.0", description="Beyond Intelligence.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

manager = InferenceManager()
manager.default_model = config.default_model
store = MemoryStore()
graph = KnowledgeGraph()
engine = AgentEngine(manager, store)
artifacts = ArtifactEngine()
research = ResearchEngine(manager)


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    division: str | None = None
    model: str = "auto"
    mode: str = "agent"  # agent | chat | route
    history: list[dict[str, str]] = Field(default_factory=list)


class ApproveRequest(BaseModel):
    permission: str


class RememberRequest(BaseModel):
    title: str
    content: str
    kind: str = "fact"
    scope: str = "global"
    tags: list[str] = Field(default_factory=list)
    importance: float = 0.5


class ResearchRequest(BaseModel):
    query: str
    max_sources: int = 5


def _sse(payload: dict[str, Any]) -> bytes:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "version": "0.1.0",
        "tagline": "Beyond Intelligence.",
        "real_inference": manager.preferred().name != "deterministic",
        "active_backend": manager.preferred().name,
    }


@app.get("/api/hardware")
def hardware():
    return detect_hardware().to_dict()


@app.get("/api/backends")
def backends():
    return [b.__dict__ for b in manager.status()]


@app.post("/api/models/select")
def select_model(payload: dict):
    model = str(payload.get("model", "auto"))
    available = [m for b in manager.status() for m in b.models]
    if model != "auto" and model not in available:
        raise HTTPException(404, f"Model not found: {model}")
    manager.default_model = model
    return {"selected": model, "active_backend": manager.preferred().name}


@app.get("/api/divisions")
def divisions():
    return [
        {
            "id": d.id,
            "name": d.name,
            "role": d.role,
            "tools": list(d.tools),
            "tags": list(d.tags),
            "temperature": d.temperature,
            "verification": d.verification,
        }
        for d in DIVISIONS.values()
    ]


@app.get("/api/tools")
def tools():
    return [
        {
            "name": s.name,
            "description": s.description,
            "risk": s.risk,
            "permissions": s.permissions,
        }
        for s in engine.registry.specs()
    ]


@app.post("/api/approve")
def approve(req: ApproveRequest):
    engine.policy.approve(req.permission)
    store.audit("approval", req.permission)
    return engine.policy.snapshot()


@app.get("/api/permissions")
def permissions():
    return engine.policy.snapshot()


@app.post("/api/route")
def route_endpoint(req: ChatRequest):
    return route(req.message, manager).to_dict()


@app.post("/api/chat")
async def chat(req: ChatRequest):
    async def stream():
        if req.mode == "route":
            yield _sse({"kind": "route", "content": "", "meta": route(req.message, manager).to_dict()})
            return
        div = DIVISIONS.get(req.division or "") if req.division else None
        async for event in engine.run(
            req.message,
            session_id=req.session_id,
            division=div,
            history=req.history,
            model=req.model,
        ):
            yield _sse({"kind": event.kind, "content": event.content, "meta": event.meta})

    return StreamingResponse(stream(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
    })


@app.post("/api/verify")
async def verify_endpoint(payload: dict):
    report = await verify(str(payload.get("answer", "")), manager)
    return report


@app.post("/api/research")
async def research_endpoint(req: ResearchRequest):
    return await research.run(req.query, req.max_sources)


@app.get("/api/sessions")
def sessions():
    return store.sessions()


@app.get("/api/history/{session_id}")
def history(session_id: str):
    return store.messages(session_id)


@app.delete("/api/history/{session_id}")
def clear_history(session_id: str):
    return {"deleted": store.clear_session(session_id)}


@app.post("/api/history/{session_id}/branch")
def branch_history(session_id: str, payload: dict):
    copied = store.branch(
        session_id, int(payload["message_id"]), str(payload["new_session_id"])
    )
    return {"copied": copied, "session_id": payload["new_session_id"]}


@app.get("/api/memory")
def list_memory(limit: int = 100):
    return store.list_memories(limit)


@app.post("/api/memory")
def add_memory(req: RememberRequest):
    mid = store.remember(req.title, req.content, req.kind, req.scope, req.tags, req.importance)
    return {"id": mid}


@app.delete("/api/memory/{memory_id}")
def delete_memory(memory_id: int):
    return {"deleted": store.delete_memory(memory_id)}


@app.get("/api/memory/search")
def search_memory(q: str, limit: int = 8):
    return store.recall(q, limit=limit)


@app.get("/api/audit")
def audit_log(limit: int = 100):
    return store.audit_log(limit)


@app.get("/api/stats")
def stats():
    return {
        "memory": store.stats(),
        "graph": graph.stats(),
        "artifacts": len(artifacts.list()),
    }


@app.get("/api/checkpoints/{session_id}")
def checkpoints(session_id: str):
    return store.checkpoints(session_id)


@app.post("/api/checkpoints/{session_id}")
def checkpoint(session_id: str, payload: dict):
    return {
        "id": store.checkpoint(
            session_id, str(payload.get("label", "checkpoint")),
            json.dumps(payload.get("payload", {}))
        )
    }


@app.get("/api/graph")
def get_graph():
    g = graph.graph
    return {
        "nodes": [{"id": n, **a} for n, a in g.nodes(data=True)],
        "edges": [{"source": u, "target": v, **a} for u, v, a in g.edges(data=True)],
        "stats": graph.stats(),
    }


@app.post("/api/graph/entity")
def add_entity(payload: dict):
    graph.add_entity(str(payload["name"]), **(payload.get("attrs") or {}))
    return graph.stats()


@app.post("/api/graph/relation")
def add_relation(payload: dict):
    graph.relate(str(payload["source"]), str(payload["target"]), str(payload.get("relation", "related")))
    return graph.stats()


@app.get("/api/files")
def list_workspace_files(path: str = "."):
    result = engine.registry.invoke("list_files", {"path": path}, engine_ctx())
    if not result.ok:
        raise HTTPException(400, result.error or "list failed")
    return {"path": path, "entries": result.output.splitlines()}


@app.get("/api/files/read")
def read_workspace_file(path: str):
    result = engine.registry.invoke("read_file", {"path": path}, engine_ctx())
    if not result.ok:
        raise HTTPException(400, result.error or "read failed")
    return {"path": path, "content": result.output}


@app.post("/api/files/write")
def write_workspace_file(payload: dict):
    result = engine.registry.invoke(
        "write_file",
        {"path": str(payload.get("path", "")), "content": str(payload.get("content", ""))},
        engine_ctx(),
    )
    if not result.ok:
        raise HTTPException(403, result.error or "write failed")
    return {"ok": True, "path": payload.get("path")}


def engine_ctx():
    from .tools.base import ToolContext

    return ToolContext(
        session_id="api", store=store, approved=engine.policy.approved
    )


@app.get("/api/artifacts")
def list_artifacts():
    return artifacts.list()


@app.get("/api/artifacts/{name}")
def get_artifact(name: str):
    try:
        data = artifacts.read(name)
    except FileNotFoundError:
        raise HTTPException(404, "Artifact not found")
    import mimetypes

    media = mimetypes.guess_type(name)[0] or "application/octet-stream"
    return JSONResponse(content={"name": name, "bytes": len(data), "media_type": media})


@app.get("/api/artifacts/download/{name}")
def download_artifact(name: str):
    path = config.artifacts_dir / Path(name).name
    if not path.is_file():
        raise HTTPException(404, "Artifact not found")
    return FileResponse(path, filename=path.name, media_type="application/octet-stream")


@app.post("/api/artifacts/text")
def create_text_artifact(payload: dict):
    return artifacts.text(str(payload["filename"]), str(payload["content"]))


@app.post("/api/artifacts/chart")
def create_chart(payload: dict):
    return artifacts.chart_svg(
        str(payload["filename"]),
        [float(v) for v in payload.get("values", [])],
        str(payload.get("title", "Chart")),
    )


@app.post("/api/artifacts/pdf")
def create_pdf(payload: dict):
    try:
        return artifacts.pdf(
            str(payload["filename"]), str(payload.get("title", "Report")),
            [str(p) for p in payload.get("paragraphs", [])],
        )
    except RuntimeError as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/artifacts/docx")
def create_docx(payload: dict):
    return artifacts.docx(
        str(payload["filename"]), str(payload.get("title", "Document")),
        [str(p) for p in payload.get("paragraphs", [])],
    )


@app.post("/api/artifacts/xlsx")
def create_xlsx(payload: dict):
    rows = [[str(c) for c in row] for row in payload.get("rows", [])]
    return artifacts.xlsx(str(payload["filename"]), rows, str(payload.get("sheet", "Data")))


@app.post("/api/artifacts/zip")
def create_zip(payload: dict):
    return artifacts.project_zip(
        str(payload["filename"]),
        {str(k): str(v) for k, v in (payload.get("files") or {}).items()},
    )


@app.get("/api/benchmarks")
def benchmarks():
    """Honest benchmark status: never fabricate scores."""
    return {
        "status": "not_run",
        "scores": {},
        "message": (
            "No benchmark results are claimed. Run the reproducible suites in "
            "benchmarks/ against a loaded model to publish measured results."
        ),
    }


# ---- static frontend ---------------------------------------------------
@app.get("/{full_path:path}")
def spa(full_path: str):
    dist = config.root / "app" / "dist"
    candidate = (dist / full_path).resolve()
    if candidate.is_file() and dist.resolve() in candidate.parents:
        return FileResponse(candidate)
    index = dist / "index.html"
    if index.is_file():
        return FileResponse(index)
    return JSONResponse(
        {"error": "Frontend not built. Run: npm run build in app/"}, status_code=404
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=config.host, port=config.port)
