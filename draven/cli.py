"""DRAVEN command line interface."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys

from .config import config
from .hardware import detect_hardware
from .inference.manager import InferenceManager
from .memory import MemoryStore
from .agents import DIVISIONS


async def _chat(message: str, division: str | None, model: str, session: str) -> None:
    from .agents import AgentEngine

    engine = AgentEngine()
    div = DIVISIONS.get(division or "") if division else None
    async for event in engine.run(message, session_id=session, division=div, model=model):
        if event.kind == "token":
            sys.stdout.write(event.content)
            sys.stdout.flush()
        elif event.kind in {"status", "tool", "tool_result", "verification", "approval", "error"}:
            sys.stdout.write(f"\n[{event.kind}] {event.content}\n")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(prog="draven", description="DRAVEN — Beyond Intelligence.")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("status", help="Show hardware and backend status")
    sub.add_parser("serve", help="Start the DRAVEN API server")
    p_chat = sub.add_parser("chat", help="Chat with DRAVEN")
    p_chat.add_argument("message", nargs="*")
    p_chat.add_argument("--division", choices=list(DIVISIONS))
    p_chat.add_argument("--model", default="auto")
    p_chat.add_argument("--session", default="default")

    sub.add_parser("models", help="List detected local models")
    p_mem = sub.add_parser("memory", help="Inspect memory")
    p_mem.add_argument("--search")
    p_mem.add_argument("--stats", action="store_true")

    args = parser.parse_args()
    config.ensure_dirs()

    if args.cmd == "status":
        mgr = InferenceManager()
        print(json.dumps({
            "hardware": detect_hardware().to_dict(),
            "backends": [b.__dict__ for b in mgr.status()],
            "active": mgr.preferred().name,
        }, indent=2))
    elif args.cmd == "models":
        mgr = InferenceManager()
        for b in mgr.status():
            print(f"{b.name}: available={b.available} models={b.models}")
    elif args.cmd == "chat":
        msg = " ".join(args.message) or input("DRAVEN> ")
        asyncio.run(_chat(msg, args.division, args.model, args.session))
    elif args.cmd == "memory":
        store = MemoryStore()
        if args.search:
            print(json.dumps(store.recall(args.search), indent=2, ensure_ascii=False))
        else:
            print(json.dumps(store.stats() if args.stats else store.list_memories(), indent=2, ensure_ascii=False))
    elif args.cmd == "serve":
        from .server import app
        import uvicorn

        uvicorn.run(app, host=config.host, port=config.port)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
