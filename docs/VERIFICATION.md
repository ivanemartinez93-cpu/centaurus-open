# Verification / Verificación

## Reproduce

From the project root:

```sh
python -W error::ResourceWarning -m unittest discover -s tests -v
python -m centaurus audit
python -m centaurus benchmark --rounds 100
python -m centaurus workflow examples/review.json
python -m pip wheel --no-build-isolation --no-deps --no-index . -w dist
```

Build verification requires setuptools to be available in the build environment. Install the resulting wheel in a fresh virtual environment with `pip install --no-index --no-deps`. Verify the installed command and use the installed executable for the optional integration checks:

```sh
# Install mcp==1.29.0 separately to reproduce the independent SDK check.
python scripts/verify_mcp.py --executable /absolute/path/to/centaurus
python scripts/verify_codex.py /absolute/path/to/centaurus
```

## Evidence for 0.2.0

| Check | Observed result |
| --- | --- |
| Recovered source | Complete Git bundle at `5fee613618aeb13b4bac24064def678121d0683e`; 24/24 original tests passed. |
| Local Python 3.12.16 suite | 37/37. Includes real MCP stdio subprocess, loopback HTTP fixture, workflow limits and ordering, catalog extension, export, and SQLite. |
| Install | Built offline and installed into a fresh environment with no runtime dependencies. |
| MCP SDK 1.29.0 | Real stdio handshake, discovery and `route_task` passed for protocol 2025-11-25. |
| Codex 0.172.0-alpha.2 | Real installed client discovered both tools. The execution environment blocked creation of a protected Codex thread, so a call inside a Codex session remains unverified. |
| Claude Code and Gemini CLI | Documented stdio registration and native skill export. Their actual client sessions were unavailable. |
| Ollama | Real loopback transport against a synthetic API fixture. Live local inference with Ollama weights remains unverified. |
| Benchmark | 12/12 expected routes over the fixed synthetic set. The mocked repeated-request fixture went from eight calls to one with identical output. This measures call reuse, not actual token cost or model quality. |
| Catalog | 24 built-in original recipes and 100 unique public candidate links. No third-party source included. |

## Release audit

| Control | Outcome |
| --- | --- |
| Source provenance | The inherited MIT notice and original built-in skills are retained. Public candidates are URLs only. |
| Read-only integration | MCP shows only two catalog tools. Tests exercise invalid messages and reject unavailable methods. |
| Data and execution | No network or subprocess in default routing. Workflows do not run model-suggested commands. The local adapter rejects redirects, tool call replies and uninstalled models. |
| Store and boundaries | SQLite keys are bound as parameters, new files are private on POSIX, and policies for plaintext storage and trusted directories are documented. |
| Resource limits | Frame limits, catalog and workflow size limits, maximum steps, prompt and response limits, local socket timeout, output cap and call budget. |
| Release scan | The release tree was checked for secret patterns, machine-specific paths, unintended binary files and tracked runtime data. This is a scoped source and functional review. |

Las comprobaciones anteriores usan casos sintéticos. Las pruebas del SDK y del transporte local pueden repetirse sin invocar una API paga. Las sesiones reales de Claude Code, Gemini CLI y la inferencia de Ollama quedan pendientes.
