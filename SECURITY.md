# Security policy

## Report a vulnerability

Use GitHub's private vulnerability reporting on this repository when available. Include the affected version, impact, and a minimal synthetic reproduction. Keep credentials, customer data, and personal documents outside the report.

## Trust boundaries

- The router works offline and returns instructions. It does not execute referenced candidates.
- MCP stdio exposes two read-only catalog tools. They cannot read the SQLite store, access files chosen by the caller, start processes, or invoke another provider.
- Workflows use a validated, bounded graph. Local inference requires an explicit model. Model outputs are text, get serialized as data, and are never executable.
- Ollama uses literal loopback with no redirects or proxy. Run a trusted daemon with cloud features disabled. A loopback address authenticates neither the process behind the port nor its network isolation. The CLI applies a socket timeout, request and response size limits, and a generation cap.
- SQLite memory is plaintext. Use a private directory and keep sensitive values out of shell arguments and version control. Namespaces are logical partitions, not permissions. Deleting a record is not secure erasure.
- The host assistant is responsible for its own data transmission, tool permissions and inference charges. Use synthetic inputs for compatibility checks.

See [verification](docs/VERIFICATION.md) for release checks and their scope.
