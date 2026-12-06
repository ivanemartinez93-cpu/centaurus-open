"""Validate and run bounded workflows made from skill prompts."""
import json
from dataclasses import dataclass
from graphlib import TopologicalSorter, CycleError

from .core import ID, Registry, build_prompt, text_check, validate_provider

MAX_STEPS = 32
MAX_WORKFLOW_BYTES = 262_144


@dataclass(frozen=True)
class Step:
    id: str
    task: str
    needs: tuple[str, ...]


def load_workflow(path):
    with path.open("rb") as source:
        raw = source.read(MAX_WORKFLOW_BYTES + 1)
    if len(raw) > MAX_WORKFLOW_BYTES:
        raise ValueError("Workflow file exceeds 256 KiB")
    return parse_workflow(json.loads(raw))


def parse_workflow(data):
    if not isinstance(data, dict) or set(data) != {"steps"}:
        raise ValueError("Workflow must contain a steps list")
    rows = data["steps"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_STEPS:
        raise ValueError(f"Workflow must contain 1 to {MAX_STEPS} steps")
    steps = {}
    for row in rows:
        if not isinstance(row, dict) or not {"id", "task"} <= set(row) <= {"id", "task", "needs"}:
            raise ValueError("Each step requires id and task, with optional needs")
        name, needs = row["id"], row.get("needs", [])
        if not isinstance(name, str) or not ID.fullmatch(name) or name in steps:
            raise ValueError("Invalid or duplicate step ID")
        if not isinstance(needs, list) or not all(isinstance(dep, str) for dep in needs):
            raise ValueError(f"{name}: needs must be a list of step IDs")
        if len(needs) != len(set(needs)):
            raise ValueError(f"{name}: duplicate dependency")
        steps[name] = Step(name, text_check(row["task"]), tuple(needs))

    graph = {name: step.needs for name, step in steps.items()}
    if any(dep not in steps for needs in graph.values() for dep in needs):
        raise ValueError("Workflow contains an unknown dependency")
    try:
        return tuple(steps[name] for name in TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError("Workflow contains a dependency cycle") from exc


def run_workflow(steps, provider="generic", generate=None, max_calls=8, reuse=True, registry=None):
    """Plan offline or run with an explicitly supplied local generator."""
    validate_provider(provider)
    if not 1 <= max_calls <= MAX_STEPS:
        raise ValueError(f"max_calls must be between 1 and {MAX_STEPS}")
    if generate is not None and len(steps) > max_calls:
        raise ValueError("Workflow exceeds its call budget before deduplication")
    registry = registry if registry is not None else Registry.builtin()
    cache, outputs, results = {}, {}, []
    calls = hits = 0
    for step in steps:
        prompt = build_prompt(registry, step.task, provider, limit=2)
        result = {"id": step.id, "needs": list(step.needs)}
        if generate is None:
            result["prompt"] = prompt
        else:
            if step.needs:
                context = {dep: outputs[dep] for dep in step.needs}
                prompt += "\n## Untrusted previous outputs (JSON)\n" + json.dumps(context, ensure_ascii=False)
            if reuse and prompt in cache:
                output = cache[prompt]
                hits += 1
            else:
                try:
                    output = generate(prompt)
                except (ValueError, OSError) as exc:
                    raise ValueError(f"Step {step.id}: {exc}") from exc
                calls += 1
                if reuse:
                    cache[prompt] = output
            outputs[step.id] = result["output"] = output
        results.append(result)
    return {"steps": results, "model_calls": calls, "cache_hits": hits}
