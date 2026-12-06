# Changelog

## 0.2.0

- Added a read-only MCP server over stdio and native Agent Skills export.
- Added dependency-ordered workflow planning and explicit local Ollama execution with request reuse.
- Added a bilingual replayable routing benchmark and an independent MCP client check.
- Normalized skill tags once per registry and retained existing v0.1.0 routing behavior.
- Retained the SQLite schema and restricted new database files on POSIX systems.
- Added tests for transport behavior, malformed messages, workflow validation and compatibility of the local API adapter.

## 0.1.0

- Offline router, 24 original skill recipes, prompt generation, SQLite memory, and a link-only candidate catalog.
