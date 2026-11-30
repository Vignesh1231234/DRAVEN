"""Real tests for the DRAVEN cognitive core. Run: python -m unittest discover -s tests"""
from __future__ import annotations

import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from draven.agents.divisions import choose_division
from draven.artifacts import ArtifactEngine
from draven.inference.deterministic import DeterministicBackend, safe_eval
from draven.inference.manager import InferenceManager
from draven.memory.store import MemoryStore
from draven.router import route
from draven.tools.base import ToolContext
from draven.tools.builtin import CalculatorTool, FileWriteTool, TerminalTool
from draven.verification import verify


class TestDeterministic(unittest.TestCase):
    def test_safe_eval(self):
        self.assertAlmostEqual(safe_eval("2+2"), 4)
        self.assertAlmostEqual(safe_eval("sqrt(81) + 2^5"), 41)
        self.assertAlmostEqual(safe_eval("log10(1000)"), 3)

    def test_rejects_code_execution(self):
        with self.assertRaises(Exception):
            safe_eval("__import__('os').system('echo hacked')")

    def test_unit_conversion(self):
        backend = DeterministicBackend()
        async def run():
            return [c.text async for c in backend.generate(
                type("R", (), {"messages": [{"role": "user", "content": "convert 10 km to miles"}]})()
            )]
        out = "".join(asyncio.run(run()))
        self.assertIn("6.21371", out)

    def test_honest_refusal(self):
        backend = DeterministicBackend()
        async def run():
            return [c.text async for c in backend.generate(
                type("R", (), {"messages": [{"role": "user", "content": "write a poem about the sea"}]})()
            )]
        out = "".join(asyncio.run(run()))
        self.assertIn("No language model is loaded", out)


class TestTools(unittest.TestCase):
    def test_calculator(self):
        r = CalculatorTool().run({"expression": "6*7"}, ToolContext())
        self.assertTrue(r.ok)
        self.assertEqual(r.output, "42")

    def test_sandbox_escape_blocked(self):
        r = FileWriteTool().run(
            {"path": "../../../escape.txt", "content": "x"},
            ToolContext(approved={"file.write"}),
        )
        self.assertFalse(r.ok)

    def test_terminal_requires_approval(self):
        r = TerminalTool().run({"command": "echo hi"}, ToolContext())
        self.assertFalse(r.ok)
        self.assertIn("not approved", r.error)


class TestMemory(unittest.TestCase):
    def test_encrypted_storage_and_recall(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"DRAVEN_DATA": tmp}):
                store = MemoryStore()
                mid = store.remember("quantum", "Quantum computing uses qubits and superposition.", importance=0.9)
                raw = (Path(tmp) / "draven.sqlite3").read_bytes()
                self.assertNotIn(b"Quantum computing uses qubits", raw)
                hits = store.recall("quantum qubits")
                self.assertTrue(any(h["id"] == mid for h in hits))
                store.add_message("s1", "user", "secret message")
                self.assertEqual(store.messages("s1")[0]["content"], "secret message")
                first_id = store.add_message("s1", "assistant", "branch point")
                copied = store.branch("s1", first_id, "s2")
                self.assertEqual(copied, 2)
                self.assertEqual(len(store.messages("s2")), 2)
                self.assertTrue(store.delete_memory(mid))


class TestVerification(unittest.TestCase):
    def test_detects_arithmetic_mismatch(self):
        report = asyncio.run(verify("The result is 2+2 = 5.", InferenceManager()))
        self.assertFalse(report["consistent"])
        self.assertTrue(any(i["kind"] == "arithmetic_mismatch" for i in report["issues"]))

    def test_accepts_correct_math(self):
        report = asyncio.run(verify("The result is 2+2 = 4.", InferenceManager()))
        self.assertTrue(report["consistent"])


class TestRouting(unittest.TestCase):
    def test_division_selection(self):
        self.assertEqual(choose_division("debug this python function").id, "forge")
        self.assertEqual(choose_division("find credible sources and citations").id, "oracle")
        self.assertEqual(choose_division("hello").id, "prime")

    def test_adaptive_complexity(self):
        mgr = InferenceManager()
        simple = route("hi", mgr)
        hard = route("Analyze and compare this architecture; prove correctness and evaluate tradeoffs", mgr)
        self.assertLess(simple.complexity, hard.complexity)
        self.assertGreaterEqual(hard.reasoning_budget, simple.reasoning_budget)


class TestArtifacts(unittest.TestCase):
    def test_text_chart_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"DRAVEN_DATA": tmp}):
                a = ArtifactEngine()
                self.assertTrue(a.text("x.md", "# hi")["bytes"] > 0)
                self.assertTrue(a.chart_svg("c.svg", [1, 2, 3])["bytes"] > 0)
                z = a.project_zip("p.zip", {"a.py": "print(1)"})
                self.assertTrue(z["bytes"] > 0)
                doc = a.docx("d.docx", "Title", ["Paragraph one"])
                xls = a.xlsx("s.xlsx", [["A", "B"], ["1", "2"]])
                import zipfile
                self.assertTrue(zipfile.is_zipfile(Path(tmp) / "artifacts" / "d.docx"))
                self.assertTrue(zipfile.is_zipfile(Path(tmp) / "artifacts" / "s.xlsx"))
                self.assertTrue(doc["bytes"] > 0 and xls["bytes"] > 0)
                self.assertEqual(len(a.list()), 5)


if __name__ == "__main__":
    unittest.main()
