import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from centaurus.benchmark import CASES, benchmark
from centaurus.core import Memory, Registry, route
from centaurus.export import export_skills
from centaurus.mcp import MAX_FRAME, serve
from centaurus.ollama import Ollama
from centaurus.workflow import load_workflow, parse_workflow, run_workflow


def rpc(method, request_id=None, params=None):
    request = {"jsonrpc": "2.0", "method": method}
    if request_id is not None:
        request["id"] = request_id
    if params is not None:
        request["params"] = params
    return request


def initialization():
    return [
        rpc("initialize", 1, {"protocolVersion": "2025-11-25", "capabilities": {},
                              "clientInfo": {"name": "test", "version": "1"}}),
        rpc("notifications/initialized"),
    ]


class MCPTest(unittest.TestCase):
    def test_stdio_subprocess(self):
        requests = [
            rpc("tools/list", 0),
            *initialization(),
            rpc("tools/list", 2),
            rpc("tools/call", 3, {"name": "route_task", "arguments": {"task": "unit tests"}}),
            rpc("tools/call", 4, {"name": "list_skills"}),
            rpc("tools/call", 5, {"name": "route_task", "arguments": {"task": False}}),
            rpc("memory/get", 6),
            rpc("tools/call", 7, {"name": "route_task", "arguments": {"task": "unit tests", "limit": True}}),
        ]
        wire = "\n".join(map(json.dumps, requests)) + "\n"
        process = subprocess.run([sys.executable, "-m", "centaurus", "mcp"],
                                 input=wire, text=True, capture_output=True, check=True, timeout=10)
        results = {row["id"]: row for row in map(json.loads, process.stdout.splitlines())}
        self.assertEqual(len(results), 8)
        self.assertEqual(results[0]["error"]["code"], -32002)
        self.assertEqual(results[1]["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual(len(results[2]["result"]["tools"]), 2)
        self.assertEqual(json.loads(results[3]["result"]["content"][0]["text"])[0]["id"], "test-design")
        self.assertEqual(len(json.loads(results[4]["result"]["content"][0]["text"])), 24)
        self.assertTrue(results[5]["result"]["isError"])
        self.assertEqual(results[6]["error"]["code"], -32601)
        self.assertTrue(results[7]["result"]["isError"])
        self.assertEqual(process.stderr, "")

    def test_invalid_frame_recovery(self):
        output = io.BytesIO()
        serve(io.BytesIO(b"x" * (MAX_FRAME + 50) + b'\n\xff\n'
                         b'{"jsonrpc":"2.0","id":"alive","method":"ping"}\n'), output)
        rows = list(map(json.loads, output.getvalue().splitlines()))
        self.assertEqual([row.get("error", {}).get("code") for row in rows], [-32700, -32700, None])
        self.assertEqual(rows[-1]["id"], "alive")


class WorkflowTest(unittest.TestCase):
    def test_example_is_ordered_and_offline(self):
        steps = load_workflow(Path("examples/review.json"))
        report = run_workflow(steps)
        self.assertEqual([row["id"] for row in report["steps"]], ["review", "tests", "release"])
        self.assertEqual(report["model_calls"], 0)

    def test_validation(self):
        for data in ({}, {"steps": [[]]}, {"steps": []}, {"steps": [
            {"id": "x", "task": "review", "needs": ["missing"]}]}, {"steps": [
            {"id": "x", "task": "review", "needs": ["x"]}]}, {"steps": [
            {"id": "x", "task": "review"}, {"id": "x", "task": "test"}]}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_workflow(data)

    def test_dependencies_as_data_and_budget(self):
        steps = parse_workflow({"steps": [
            {"id": "x", "task": "review"},
            {"id": "y", "task": "review"},
            {"id": "z", "task": "review", "needs": ["x", "y"]},
        ]})
        calls = []

        def generate(prompt):
            calls.append(prompt)
            return "output\n"

        with self.assertRaisesRegex(ValueError, "budget"):
            run_workflow(steps, generate=generate, max_calls=2)
        self.assertEqual(calls, [])
        report = run_workflow(steps, generate=generate, max_calls=3)
        self.assertEqual(len(calls), 2)
        self.assertEqual(report["cache_hits"], 1)
        self.assertIn('{"x": "output\\n", "y": "output\\n"}', calls[-1])
        self.assertIn("Untrusted previous outputs", calls[-1])

    def test_failed_step_never_runs_dependents(self):
        steps = load_workflow(Path("examples/review.json"))
        calls = []

        def fail(prompt):
            calls.append(prompt)
            raise OSError("provider unavailable")

        with self.assertRaisesRegex(ValueError, "Step review"):
            run_workflow(steps, generate=fail)
        self.assertEqual(len(calls), 1)


class OllamaTest(unittest.TestCase):
    def setUp(self):
        self.received = []
        self.redirect = False
        self.models = [{"name": "local:latest", "digest": "a" * 64, "size": 100}]
        self.answer = {"done": True, "message": {"content": "generated"}}
        case = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                case.received.append((self.path, None))
                self.reply({"models": case.models})

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                case.received.append((self.path, payload))
                self.reply(case.answer)

            def reply(self, value):
                self.send_response(302 if case.redirect else 200)
                if case.redirect:
                    self.send_header("Location", "http://127.0.0.1/forbidden")
                self.end_headers()
                self.wfile.write(json.dumps(value).encode())

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(self.server.shutdown)
        self.client = Ollama("local", port=self.server.server_port, max_tokens=123)

    def test_real_loopback_http_and_request_contract(self):
        self.client.check_model()
        self.assertEqual(self.client.generate("test"), "generated")
        self.assertEqual([path for path, _ in self.received], ["/api/tags", "/api/chat"])
        payload = self.received[-1][1]
        self.assertEqual(payload["options"]["num_predict"], 123)
        self.assertEqual(payload["messages"], [{"role": "user", "content": "test"}])
        self.assertNotIn("tools", payload)

    def test_no_redirect_or_uninstalled_cloud_models(self):
        self.redirect = True
        with self.assertRaisesRegex(ValueError, "HTTP 302"):
            self.client.check_model()
        self.assertEqual(len(self.received), 1)
        self.redirect = False
        self.models[0]["remote_host"] = "https://example.org"
        with self.assertRaisesRegex(ValueError, "local weights"):
            self.client.check_model()
        with self.assertRaisesRegex(ValueError, "installed local model"):
            Ollama("model:cloud")
        self.assertEqual([path for path, _ in self.received], ["/api/tags", "/api/tags"])

    def test_rejects_tool_calls_and_oversized_input(self):
        with self.assertRaisesRegex(ValueError, "byte limit"):
            self.client.generate("é" * 24_001)
        self.assertEqual(self.received, [])
        self.answer["message"]["tool_calls"] = [{"function": {"name": "unused"}}]
        with self.assertRaisesRegex(ValueError, "plain-text"):
            self.client.generate("test")


class ExportAndMemoryTest(unittest.TestCase):
    def test_agent_skill_export_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "skills"
            self.assertEqual(export_skills(target), 24)
            files = list(target.glob("*/SKILL.md"))
            self.assertEqual(len(files), 24)
            for file in files:
                self.assertTrue(file.read_text(encoding="utf-8").startswith(f"---\nname: {file.parent.name}\n"))
            with self.assertRaises(FileExistsError):
                export_skills(target)

    @unittest.skipUnless(os.name == "posix", "POSIX file modes")
    def test_memory_permissions_and_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "database"
            Memory(db).put("test", "x", "stored")
            self.assertEqual(Memory(db).get("test", "x"), "stored")
            self.assertEqual(db.stat().st_mode & 0o777, 0o600)
            link = db.with_suffix(".link")
            link.symlink_to(db)
            with self.assertRaisesRegex(ValueError, "symbolic link"):
                Memory(link)

    def test_skill_catalog_is_explicit_and_preserves_builtins(self):
        source = Registry.builtin()
        extended = source.with_catalog(Path("examples/skills.json"))
        task = "redondeo bancario"
        self.assertEqual(route(source, task)[0].skill.id, "task-plan")
        self.assertEqual(route(extended, task)[0].skill.id, "rounding-tests")
        with self.assertRaisesRegex(ValueError, "unique IDs"):
            extended.with_catalog(Path("examples/skills.json"))

    def test_benchmark(self):
        report = benchmark(1)
        self.assertEqual(report["route_correct"], len(CASES))
        self.assertEqual(report["synthetic_requests"],
                         {"baseline": 8, "deduplicated": 1, "matching_outputs": True})
