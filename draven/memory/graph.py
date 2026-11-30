"""Persistent knowledge graph (NetworkX) for entity/relation memory."""
from __future__ import annotations

import json
import threading

import networkx as nx

from ..config import config


class KnowledgeGraph:
    def __init__(self) -> None:
        config.ensure_dirs()
        self._lock = threading.Lock()
        self.graph = nx.DiGraph()
        if config.graph_path.exists():
            try:
                data = json.loads(config.graph_path.read_text(encoding="utf-8"))
                self.graph.add_nodes_from(
                    (n["id"], n.get("attrs", {})) for n in data.get("nodes", [])
                )
                self.graph.add_edges_from(
                    (e["source"], e["target"], e.get("attrs", {}))
                    for e in data.get("edges", [])
                )
            except Exception:
                pass

    def save(self) -> None:
        with self._lock:
            data = {
                "nodes": [
                    {"id": n, "attrs": a} for n, a in self.graph.nodes(data=True)
                ],
                "edges": [
                    {"source": u, "target": v, "attrs": a}
                    for u, v, a in self.graph.edges(data=True)
                ],
            }
            config.graph_path.write_text(
                json.dumps(data, indent=2), encoding="utf-8"
            )

    def add_entity(self, name: str, **attrs) -> None:
        self.graph.add_node(name, **attrs)
        self.save()

    def relate(self, source: str, target: str, relation: str) -> None:
        self.graph.add_edge(source, target, relation=relation)
        self.save()

    def neighbors(self, name: str) -> list[dict]:
        if name not in self.graph:
            return []
        out = []
        for _, dst, data in self.graph.out_edges(name, data=True):
            out.append({"node": dst, "relation": data.get("relation", "related")})
        for src, _, data in self.graph.in_edges(name, data=True):
            out.append({"node": src, "relation": f"← {data.get('relation', 'related')}"})
        return out

    def stats(self) -> dict:
        return {
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges(),
        }
