"""A fixed, synthetic bilingual routing and request-reuse benchmark."""
import statistics
from time import perf_counter_ns

from .core import Registry, route
from .workflow import parse_workflow, run_workflow

CASES = (
    ("Write unit tests, including boundary cases", "test-design"),
    ("Auditoría de seguridad de los permisos", "security-review"),
    ("Investigate this bug with a minimal reproduction", "debugging"),
    ("Conciliación de dos extractos", "reconciliation"),
    ("Compare this benchmark against the baseline", "benchmark"),
    ("Revisar la calidad de datos", "data-quality"),
    ("Update the architecture diagram", "architecture"),
    ("Necesito observabilidad y logs", "observability"),
    ("Draft a release checklist", "release-check"),
    ("Use a local model to prototype", "local-ai"),
    ("xyzzy", "task-plan"),
    ("Conexión MCP para un servidor local", "mcp-integration"),
)


def benchmark(rounds=100):
    if not 1 <= rounds <= 10_000:
        raise ValueError("Benchmark rounds must be 1 to 10000")
    registry = Registry.builtin()
    cases = []
    for task, expected in CASES:
        actual = route(registry, task, limit=1)[0].skill.id
        cases.append({"task": task, "expected": expected, "actual": actual})
    timings = []
    for _ in range(rounds):
        start = perf_counter_ns()
        for task, _ in CASES:
            route(registry, task, limit=1)
        timings.append((perf_counter_ns() - start) / len(CASES) / 1000)

    workflow = parse_workflow({"steps": [
        {"id": f"step-{index}", "task": "Write unit tests"} for index in range(8)
    ]})
    baseline = run_workflow(workflow, provider="ollama", generate=lambda _: "example", reuse=False)
    reused = run_workflow(workflow, provider="ollama", generate=lambda _: "example")
    return {
        "route_correct": sum(row["actual"] == row["expected"] for row in cases),
        "route_cases": cases,
        "rounds": rounds,
        "median_microseconds_per_route": round(statistics.median(timings), 2),
        "synthetic_requests": {
            "baseline": baseline["model_calls"],
            "deduplicated": reused["model_calls"],
            "matching_outputs": baseline["steps"] == reused["steps"],
        },
    }
