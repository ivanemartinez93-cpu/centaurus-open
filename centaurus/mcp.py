"""Local stdio MCP server exposing the built-in skill catalog and router."""
import json
import sys

from . import __version__
from .core import Registry, route

PROTOCOL = "2025-11-25"
SUPPORTED = {PROTOCOL, "2025-06-18", "2025-03-26", "2024-11-05"}
MAX_FRAME = 262_144

TOOLS = [
    {
        "name": "list_skills",
        "description": "List built-in CENTAURUS skill IDs and titles.",
        "inputSchema": {"type": "object", "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "route_task",
        "description": "Find and read built-in skill instructions for a task.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "minLength": 1, "maxLength": 20000},
                "limit": {"type": "integer", "minimum": 1, "maximum": 8},
            },
            "required": ["task"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
]


def tool_result(value, error=False):
    result = {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}]}
    if error:
        result["isError"] = True
    return result


class Server:
    def __init__(self):
        self.registry = Registry.builtin()
        self.negotiated = False
        self.ready = False

    def call_tool(self, name, args):
        if name == "list_skills" and not args:
            return tool_result([{"id": skill.id, "title": skill.title} for skill in self.registry.skills])
        if name == "route_task" and set(args) <= {"task", "limit"} and "task" in args:
            try:
                matches = route(self.registry, args["task"], args.get("limit", 3))
            except ValueError as exc:
                return tool_result({"error": str(exc)}, error=True)
            return tool_result([
                {"id": item.skill.id, "score": item.score, "matched": item.matched,
                 "steps": item.skill.steps, "acceptance": item.skill.acceptance}
                for item in matches
            ])
        return tool_result({"error": "Unknown tool or invalid arguments"}, error=True)

    def receive(self, message):
        if (not isinstance(message, dict) or message.get("jsonrpc") != "2.0"
                or not isinstance(message.get("method"), str)):
            return error_response(None, -32600, "Invalid request")
        method = message["method"]
        if "id" not in message:
            if method == "notifications/initialized" and self.negotiated:
                self.ready = True
            return None

        request_id = message["id"]
        if type(request_id) not in (str, int):
            return error_response(None, -32600, "Invalid request ID")
        params = message.get("params", {})
        if not isinstance(params, dict):
            return error_response(request_id, -32602, "Invalid params")
        if method == "ping":
            result = {}
        elif method == "initialize" and not self.negotiated:
            version = params.get("protocolVersion")
            if not isinstance(version, str):
                return error_response(request_id, -32602, "Protocol version is required")
            self.negotiated = True
            result = {
                "protocolVersion": version if version in SUPPORTED else PROTOCOL,
                "serverInfo": {"name": "centaurus-open", "version": __version__},
                "capabilities": {"tools": {}},
            }
        elif not self.ready:
            return error_response(request_id, -32002, "Server is not initialized")
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            arguments = params.get("arguments", {})
            if not isinstance(params.get("name"), str) or not isinstance(arguments, dict):
                return error_response(request_id, -32602, "Invalid tool request")
            result = self.call_tool(params["name"], arguments)
        else:
            return error_response(request_id, -32601, "Method not found")
        return {"jsonrpc": "2.0", "id": request_id, "result": result}


def error_response(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def serve(source=None, sink=None):
    source = sys.stdin.buffer if source is None else source
    sink = sys.stdout.buffer if sink is None else sink
    server = Server()
    while line := source.readline(MAX_FRAME + 1):
        if len(line) > MAX_FRAME:
            while line and not line.endswith(b"\n"):
                line = source.readline(MAX_FRAME + 1)
            response = error_response(None, -32700, "Frame too large")
        else:
            try:
                response = server.receive(json.loads(line))
            except (UnicodeError, ValueError, RecursionError):
                response = error_response(None, -32700, "Parse error")
        if response is not None:
            sink.write((json.dumps(response, ensure_ascii=True) + "\n").encode("ascii"))
            sink.flush()
    return 0
