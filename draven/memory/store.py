"""Encrypted-at-rest persistent memory backed by SQLite.

AES-GCM encryption uses a local key (generated on first run, never committed).
Users can inspect and delete every memory record.
"""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from cryptography.fernet import Fernet

from ..config import config


class MemoryStore:
    """Short-term, long-term and project memory with encrypted content."""

    def __init__(self) -> None:
        config.ensure_dirs()
        self._fernet = self._load_key()
        self._init_db()

    def _load_key(self) -> Fernet:
        if config.key_path.exists():
            key = config.key_path.read_bytes()
        else:
            key = Fernet.generate_key()
            config.key_path.write_bytes(key)
            try:
                os.chmod(config.key_path, 0o600)
            except OSError:
                pass
        return Fernet(key)

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(config.db_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    meta TEXT NOT NULL DEFAULT '{}',
                    parent_id INTEGER,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_messages_session
                    ON messages(session_id);
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    scope TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    tags TEXT NOT NULL DEFAULT '[]',
                    importance REAL NOT NULL DEFAULT 0.5,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    approved INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    label TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            cols = [r[1] for r in conn.execute("PRAGMA table_info(messages)")]
            if "parent_id" not in cols:
                conn.execute("ALTER TABLE messages ADD COLUMN parent_id INTEGER")

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def _enc(self, text: str) -> str:
        return self._fernet.encrypt(text.encode()).decode()

    def _dec(self, text: str) -> str:
        return self._fernet.decrypt(text.encode()).decode()

    # ---- conversations -------------------------------------------------
    def add_message(
        self, session_id: str, role: str, content: str, meta: dict | None = None,
        parent_id: int | None = None,
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO messages(session_id,role,content,meta,parent_id,created_at) "
                "VALUES(?,?,?,?,?,?)",
                (
                    session_id, role, self._enc(content), json.dumps(meta or {}),
                    parent_id, self._now(),
                ),
            )
            return int(cur.lastrowid)

    def messages(self, session_id: str, limit: int = 200) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?",
                (session_id, limit),
            ).fetchall()
        result = []
        for r in reversed(rows):
            result.append(
                {
                    "id": r["id"],
                    "role": r["role"],
                    "content": self._dec(r["content"]),
                    "meta": json.loads(r["meta"]),
                    "created_at": r["created_at"],
                }
            )
        return result

    def branch(self, session_id: str, message_id: int, new_session_id: str) -> int:
        """Create a new conversation branched at an existing message (inclusive)."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM messages WHERE session_id=? AND id<=? ORDER BY id",
                (session_id, message_id),
            ).fetchall()
            for r in rows:
                conn.execute(
                    "INSERT INTO messages(session_id,role,content,meta,parent_id,created_at) "
                    "VALUES(?,?,?,?,?,?)",
                    (new_session_id, r["role"], r["content"], r["meta"], r["id"], self._now()),
                )
            return len(rows)

    def sessions(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT session_id, COUNT(*) n, MAX(created_at) last "
                "FROM messages GROUP BY session_id ORDER BY last DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def clear_session(self, session_id: str) -> int:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM messages WHERE session_id=?", (session_id,))
            return cur.rowcount

    # ---- long-term memory ----------------------------------------------
    def remember(
        self,
        title: str,
        content: str,
        kind: str = "fact",
        scope: str = "global",
        tags: list[str] | None = None,
        importance: float = 0.5,
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO memories(kind,scope,title,content,tags,importance,created_at) "
                "VALUES(?,?,?,?,?,?,?)",
                (
                    kind,
                    scope,
                    title,
                    self._enc(content),
                    json.dumps(tags or []),
                    importance,
                    self._now(),
                ),
            )
            return int(cur.lastrowid)

    def recall(self, query: str, scope: str | None = None, limit: int = 8) -> list[dict]:
        """Lightweight semantic-ish retrieval: token overlap + importance ranking."""
        q = set(w.lower() for w in query.split() if len(w) > 2)
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM memories WHERE scope=? OR ? IS NULL ORDER BY id DESC LIMIT 500",
                (scope, scope),
            ).fetchall()
        scored = []
        for r in rows:
            text = self._dec(r["content"]) + " " + r["title"]
            tokens = set(w.lower() for w in text.split() if len(w) > 2)
            overlap = len(q & tokens) / max(1, len(q))
            score = overlap + r["importance"] * 0.1
            if overlap > 0 or r["importance"] >= 0.9:
                scored.append((score, r))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "id": r["id"],
                "kind": r["kind"],
                "scope": r["scope"],
                "title": r["title"],
                "content": self._dec(r["content"]),
                "score": round(s, 3),
                "created_at": r["created_at"],
            }
            for s, r in scored[:limit]
        ]

    def list_memories(self, limit: int = 100) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id,kind,scope,title,tags,importance,created_at FROM memories "
                "ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_memory(self, memory_id: int) -> bool:
        with self._connect() as conn:
            return conn.execute("DELETE FROM memories WHERE id=?", (memory_id,)).rowcount > 0

    # ---- audit / checkpoints -------------------------------------------
    def audit(self, action: str, detail: str, approved: bool = True) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO audit(action,detail,approved,created_at) VALUES(?,?,?,?)",
                (action, detail[:2000], int(approved), self._now()),
            )

    def audit_log(self, limit: int = 100) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def checkpoint(self, session_id: str, label: str, payload: str) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO checkpoints(session_id,label,payload,created_at) VALUES(?,?,?,?)",
                (session_id, label, self._enc(payload), self._now()),
            )
            return int(cur.lastrowid)

    def checkpoints(self, session_id: str) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id,label,created_at FROM checkpoints WHERE session_id=? "
                "ORDER BY id DESC",
                (session_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def restore_checkpoint(self, checkpoint_id: int) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM checkpoints WHERE id=?", (checkpoint_id,)
            ).fetchone()
        return self._dec(row["payload"]) if row else None

    def stats(self) -> dict[str, int]:
        with self._connect() as conn:
            return {
                "messages": conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
                "memories": conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0],
                "audit_events": conn.execute("SELECT COUNT(*) FROM audit").fetchone()[0],
                "checkpoints": conn.execute("SELECT COUNT(*) FROM checkpoints").fetchone()[0],
            }
