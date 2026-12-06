"""Opt-in, text-only Ollama chat over a trusted local endpoint."""
import http.client
import json
import re

MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}\Z")
MAX_RESPONSE = 262_144
MAX_PROMPT_BYTES = 48_000


class Ollama:
    def __init__(self, model, port=11434, timeout=30, max_tokens=512):
        if not MODEL.fullmatch(model) or "cloud" in model.lower() or any(
            part in {"", ".", ".."} for part in model.split("/")
        ):
            raise ValueError("Use an installed local model name")
        if not 1 <= port <= 65535 or not 1 <= timeout <= 120 or not 1 <= max_tokens <= 2048:
            raise ValueError("Invalid local port, timeout or output token limit")
        self.model = model
        self.port = port
        self.timeout = timeout
        self.max_tokens = max_tokens

    def _request(self, path, payload=None):
        # HTTPConnection uses no environment proxy and never follows redirects.
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=self.timeout)
        try:
            connection.request(
                "GET" if payload is None else "POST",
                path,
                body=None if payload is None else json.dumps(payload),
                headers={"Content-Type": "application/json"},
            )
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError(f"Local Ollama returned HTTP {response.status}")
            raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise ValueError("Local Ollama response exceeds 256 KiB")
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("Invalid local Ollama response")
            return data
        except (OSError, http.client.HTTPException, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError("Could not read the local Ollama endpoint") from exc
        finally:
            connection.close()

    def check_model(self):
        models = self._request("/api/tags").get("models", [])
        if not isinstance(models, list):
            raise ValueError("Invalid local Ollama model listing")
        names = {self.model, self.model + ":latest"} if ":" not in self.model else {self.model}
        for model in models:
            if not isinstance(model, dict) or not isinstance(model.get("name"), str) or model["name"] not in names:
                continue
            digest, size = model.get("digest"), model.get("size")
            if (model.get("remote_host") or model.get("remote_model") or
                not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest) or
                type(size) is not int or size <= 0):
                raise ValueError("Ollama model lacks installed local weights")
            return
        raise ValueError("Requested model is not installed in local Ollama")

    def generate(self, prompt):
        if len(prompt.encode("utf-8")) > MAX_PROMPT_BYTES:
            raise ValueError("Prompt exceeds the 48,000 byte limit")
        reply = self._request("/api/chat", {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
            "options": {"num_predict": self.max_tokens, "temperature": 0},
        })
        message = reply.get("message")
        if reply.get("done") is not True or not isinstance(message, dict) or message.get("tool_calls"):
            raise ValueError("Expected one completed plain-text Ollama response")
        content = message.get("content")
        if not isinstance(content, str) or not content.strip() or len(content) > 16_000:
            raise ValueError("Ollama returned empty or oversized text")
        return content
