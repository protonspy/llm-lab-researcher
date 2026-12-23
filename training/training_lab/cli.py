"""Organised training runs on Qwen2.5-Coder."""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

from .config import REPOSITORY, ConfigError, load, registry, shrink
from .loop import execute, places
from .report import compare, read_results


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="train", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("models", help="list the models and their pinned revisions")
    sub = commands.add_parser("check", help="validate a configuration and print it in full")
    sub.add_argument("config", type=Path)
    sub = commands.add_parser("run", help="carry out one run")
    sub.add_argument("config", type=Path)
    sub.add_argument("--seed", type=int, default=0)
    sub.add_argument(
        "--smoke",
        action="store_true",
        help="every stage on 8 problems and 2 steps, into .lab/smoke; its scores mean nothing",
    )
    sub = commands.add_parser("compare", help="tabulate the results of an experiment")
    sub.add_argument("experiment")
    arguments = parser.parse_args(argv)
    try:
        return run(arguments)
    except (ConfigError, FileNotFoundError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


def run(arguments: argparse.Namespace) -> int:
    if arguments.command == "models":
        models = registry("models")
        for name, entry in models["models"].items():
            mark = "*" if name == models["default"] else " "
            print(f"{mark} {name:<14} {entry['id']:<36} {entry['license']}")
        return 0
    if arguments.command == "compare":
        groups = read_results(REPOSITORY / "experiments" / arguments.experiment)
        if not groups:
            raise ConfigError(f"experiments/{arguments.experiment}/results holds no result")
        print(compare(groups))
        return 0
    config = load(arguments.config)
    if arguments.command == "check":
        print(json.dumps(dataclasses.asdict(config), indent=1))
        return 0
    if arguments.smoke:
        config = shrink(config)
    where = places(arguments.config, config.name, arguments.seed, arguments.smoke)
    record = execute(config, arguments.seed, where, arguments.smoke)
    print(f"{record['minutes']} minutes, written to {where.result}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
