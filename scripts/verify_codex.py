"""Verify real Codex MCP discovery without starting a model turn."""
import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path


def request(server, method, params=None, request_id=None):
    message = {"method": method}
    if params is not None:
        message["params"] = params
    if request_id is not None:
        message["id"] = request_id
    server.stdin.write(json.dumps(message) + "\n")
    server.stdin.flush()
    if request_id is None:
        return None
    for line in server.stdout:
        reply = json.loads(line)
        if reply.get("id") == request_id:
            if "error" in reply:
                raise RuntimeError(reply["error"])
            return reply["result"]
    raise RuntimeError("Codex app-server exited before returning a response")


def check(executable):
    config = "mcp_servers={centaurus={command=" + json.dumps(str(executable)) + ',args=["mcp"]}}'
    with tempfile.TemporaryDirectory(prefix="centaurus-codex-") as directory:
        profile = Path(directory) / "profile"
        profile.mkdir()
        child_env = {**os.environ, "CODEX_HOME": str(profile)}
        with subprocess.Popen(
            ["codex", "app-server", "--stdio", "-c", config],
            cwd=directory, env=child_env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            encoding="utf-8",
        ) as server:
            try:
                request(server, "initialize", {
                    "clientInfo": {"name": "centaurus-smoke", "version": "1"},
                    "capabilities": {"experimentalApi": True},
                }, 1)
                request(server, "initialized")
                details = request(server, "mcpServerStatus/list", {
                    "serverName": "centaurus", "detail": "toolsAndAuthOnly",
                }, 2)
                assert set(details["data"][0]["tools"]) == {"list_skills", "route_task"}, details
                print("Codex MCP discovery passed: list_skills and route_task")
            finally:
                server.terminate()
                server.wait(timeout=5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    args = parser.parse_args()
    check(args.executable.resolve(strict=True))
