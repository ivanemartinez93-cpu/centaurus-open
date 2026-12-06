# CENTAURUS Open

[Español](README.es.md) · [Skills](docs/SKILLS.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

CENTAURUS Open is a local-first framework for sharing skill instructions across AI coding assistants. Route a task in English or Spanish, use the result in an MCP client, or run a dependency-ordered workflow against an installed local Ollama model. The core runs on Python 3.10+ with zero third-party runtime dependencies.

## Quick start

From a checkout or source archive, run the CLI directly:

```sh
python -m centaurus route "write unit tests"
python -m centaurus prompt "review this API design" --provider codex
python -m centaurus workflow examples/review.json
python -m centaurus benchmark
```

To get the `centaurus` command, install inside a virtual environment:

```sh
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell equivalent: .venv\Scripts\Activate.ps1
python -m pip install .
centaurus audit
```

The install uses setuptools. For a disconnected install with setuptools already available, use `python -m pip install --no-build-isolation --no-deps .` or install a built wheel with `--no-deps`.

## Claude Code, Codex and Gemini CLI

After installing, replace `ABSOLUTE_EXECUTABLE` with the full path to your virtual environment's `centaurus` executable. Run the command for your client:

| Client | MCP registration | Project skill directory |
| --- | --- | --- |
| Claude Code | `claude mcp add --transport stdio centaurus -- ABSOLUTE_EXECUTABLE mcp` | `.claude/skills` |
| Codex | `codex mcp add centaurus -- ABSOLUTE_EXECUTABLE mcp` | `.agents/skills` |
| Gemini CLI | `gemini mcp add centaurus ABSOLUTE_EXECUTABLE mcp` | `.gemini/skills` |

Quote the executable path as required by your shell. Ask the client to run `route_task` with a synthetic task such as “write unit tests.” Expect `test-design` in the results. The server exposes `list_skills` and `route_task` over stdio. Client authentication and billing are managed by each client.

For native skill files, run `centaurus export-skills ./exported-skills` and copy the desired skill folders into the project directory shown above. The export destination must be new. Exported skills contain original instructions in the [Agent Skills format](https://agentskills.io/specification).

## Ollama and workflows

```sh
centaurus ollama "outline unit tests for a CSV importer" --model qwen2.5:0.5b
centaurus workflow examples/review.json --model qwen2.5:0.5b --max-calls 3
```

Replace the example model with one installed in your trusted local Ollama server on `127.0.0.1:11434`. Use `--port` for a different local port. Run Ollama with `OLLAMA_NO_CLOUD=1` when using it with this project. CENTAURUS checks for installed weights, sends a text-only request, sets the generation cap, and rejects tool calls in replies. It does not pull models. See [Ollama's API reference](https://docs.ollama.com/api/chat).

A workflow step declares an `id`, a `task` and optional `needs`. The runner validates dependencies before executing. In the default offline mode it emits prompts in dependency order. With `--model`, it passes completed prerequisites as JSON to each dependent step. It stops on the first failed step and reuses identical prompts within a run. Use `--no-reuse` for independent model responses. A call budget must cover the workflow before reuse. Responses stay in the current process and are printed in the final JSON.

## Local skill catalog

Add your own trusted instructions with the JSON format in [examples/skills.json](examples/skills.json). Use it explicitly:

```sh
centaurus --catalog examples/skills.json route "bankers rounding"
```

Custom catalogs apply to the current command. They cannot override built-in IDs and are excluded from the MCP server and native export.

## Memory and verification

```sh
centaurus memory --db local/tasks.sqlite3 put demo preference "Use concise summaries"
centaurus memory --db local/tasks.sqlite3 get demo preference
centaurus memory --db local/tasks.sqlite3 delete demo preference
python -W error::ResourceWarning -m unittest discover -s tests -v
```

Use a private directory for the plaintext SQLite file. Memory is explicit and isolated by namespace within a database. The MCP server and workflows leave it outside their prompts and tool surfaces.

See [verification](docs/VERIFICATION.md) for reproduced tests and integration status, and [provenance](docs/PROVENANCE.md) for licensing and external references. Distributed under the [MIT License](LICENSE).
