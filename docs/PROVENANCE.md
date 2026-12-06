# Provenance and redistribution

CENTAURUS Open is distributed under the root MIT license. Its source, tests, skill instructions, and examples were authored for this project. The supplied v0.1.0 Git bundle contained one complete commit, `5fee613618aeb13b4bac24064def678121d0683e`. Its 24 original skill recipes are retained.

| Component | License and use |
| --- | --- |
| CENTAURUS source, recipes, tests and examples | MIT. Distributed together with the original notice. |
| Python and SQLite | Supplied by the runtime. Python is used via the standard library and SQLite is accessed through `sqlite3`. Neither is repackaged. |
| setuptools | MIT build dependency, separate from the published source and wheel. |
| GitHub Actions checkout and setup-python | MIT CI tools referenced by commit. The source distribution excludes their code. |
| Official Python MCP SDK | Apache-2.0, optional independent test client. Core and standard tests run without it. |
| Claude Code, Codex, Gemini CLI and Ollama | External products invoked or configured by their users. The project distributes setup instructions and its own adapter. Models and vendor binaries are external. |
| 100 candidate repositories | Public URLs only. Catalog validation checks structure and uniqueness. Redistribution and integration remain unapproved. |

The recovered candidate workbook yielded 100 distinct public GitHub URLs matching the baseline catalog. The release includes no upstream packages, data, code, vendor agents, plugins, credentials, or machine-specific exports from that inventory. A separate license review is required for any proposed admission.

For an integration contribution, record the upstream URL and revision, identify licenses and notices, document the call boundary and permissions, and add a reproducible test. For any vendored asset, also show that its actual files can be redistributed under compatible terms. A repository license badge alone does not establish rights to every bundled asset or model.
