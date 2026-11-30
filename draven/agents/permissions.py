"""Explicit permission policy for sensitive agent actions."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..config import config


@dataclass
class PermissionPolicy:
    session_id: str = "default"
    approved: set[str] = field(default_factory=set)
    auto_approve: bool = not config.require_approval

    def request(self, permissions: list[str]) -> list[str]:
        """Return the subset still requiring human approval."""
        if self.auto_approve:
            self.approved.update(permissions)
            return []
        return [p for p in permissions if p not in self.approved]

    def approve(self, permission: str) -> None:
        self.approved.add(permission)

    def revoke(self, permission: str) -> None:
        self.approved.discard(permission)

    def snapshot(self) -> dict:
        return {"approved": sorted(self.approved), "auto_approve": self.auto_approve}
