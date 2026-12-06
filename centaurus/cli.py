import argparse
import json
import sqlite3
import sys
from pathlib import Path

from . import __version__
from .benchmark import benchmark
from .core import Memory, PROVIDERS, Registry, audit, build_prompt, candidate_catalog, route
from .export import export_skills
from .mcp import serve
from .ollama import Ollama
from .workflow import load_workflow, run_workflow


def emit(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def add_local_options(parser):
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--max-tokens", type=int, default=512)


def local_client(args):
    client = Ollama(args.model, args.port, args.timeout, args.max_tokens)
    client.check_model()
    return client


def main(argv=None):
    parser = argparse.ArgumentParser(prog="centaurus", description="Local skill router and workflow runner.")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--catalog", type=Path, help="Add a trusted local JSON skill catalog")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("skills", "audit", "candidates", "mcp"):
        sub.add_parser(name)
    for name in ("route", "prompt", "ollama"):
        query = sub.add_parser(name)
        query.add_argument("task")
        query.add_argument("--limit", type=int, default=3)
        if name == "prompt":
            query.add_argument("--provider", choices=PROVIDERS, default="generic")
        if name == "ollama":
            query.add_argument("--model", required=True)
            add_local_options(query)
    workflow = sub.add_parser("workflow")
    workflow.add_argument("path", type=Path)
    workflow.add_argument("--provider", choices=PROVIDERS)
    workflow.add_argument("--model", help="Explicitly run with this installed local Ollama model")
    workflow.add_argument("--max-calls", type=int, default=8)
    workflow.add_argument("--no-reuse", action="store_true")
    add_local_options(workflow)
    export = sub.add_parser("export-skills")
    export.add_argument("destination", type=Path)
    bench = sub.add_parser("benchmark")
    bench.add_argument("--rounds", type=int, default=100)
    memory = sub.add_parser("memory")
    memory.add_argument("--db", type=Path, required=True)
    memory.add_argument("action", choices=["put", "get", "delete"])
    memory.add_argument("namespace")
    memory.add_argument("key")
    memory.add_argument("value", nargs="?")
    args = parser.parse_args(argv)

    try:
        registry = None
        if args.catalog:
            if args.cmd not in {"skills", "route", "prompt", "workflow", "ollama"}:
                raise ValueError("--catalog is only available for skills, route, prompt, workflow and ollama")
            registry = Registry.builtin().with_catalog(args.catalog)
        if args.cmd == "mcp":
            return serve()
        if args.cmd == "audit":
            result = audit()
            emit(result)
            return int(result["status"] != "PASS")
        if args.cmd == "candidates":
            emit(candidate_catalog())
        elif args.cmd == "memory":
            emit(run_memory(args))
        elif args.cmd == "benchmark":
            emit(benchmark(args.rounds))
        elif args.cmd == "export-skills":
            emit({"exported": export_skills(args.destination)})
        elif args.cmd == "workflow":
            steps = load_workflow(args.path)
            if args.model and args.provider not in (None, "ollama"):
                raise ValueError("--model requires the Ollama provider")
            if args.model and not len(steps) <= args.max_calls <= 32:
                raise ValueError("Workflow exceeds the allowed call budget")
            generate = local_client(args).generate if args.model else None
            provider = args.provider or ("ollama" if generate else "generic")
            emit(run_workflow(steps, provider, generate, args.max_calls, not args.no_reuse, registry))
        else:
            registry = registry if registry is not None else Registry.builtin()
            if args.cmd == "skills":
                emit([{"id": skill.id, "title": skill.title, "tags": skill.tags} for skill in registry.skills])
            elif args.cmd == "route":
                emit([{"id": item.skill.id, "score": item.score, "matched": item.matched}
                      for item in route(registry, args.task, args.limit)])
            elif args.cmd == "prompt":
                print(build_prompt(registry, args.task, args.provider, args.limit), end="")
            elif args.cmd == "ollama":
                prompt = build_prompt(registry, args.task, "ollama", args.limit)
                print(local_client(args).generate(prompt))
        return 0
    except (ValueError, OSError, sqlite3.Error, RecursionError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


def run_memory(args):
    if (args.action == "put") != (args.value is not None):
        raise ValueError("Provide a value only for put")
    Memory.validate(args.namespace, args.key)
    memory = Memory(args.db)
    if args.action == "put":
        memory.put(args.namespace, args.key, args.value)
        return {"stored": True}
    if args.action == "get":
        return {"value": memory.get(args.namespace, args.key)}
    return {"deleted": memory.delete(args.namespace, args.key)}
