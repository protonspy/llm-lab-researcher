"""Organised training runs on Qwen2.5-Coder."""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import json
import sys
from collections.abc import Iterator
from pathlib import Path

from .agent import execute_agent
from .config import REPOSITORY, ConfigError, load, registry, shrink
from .loop import execute, places
from .online import execute_online, execute_search, find_band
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
    sub = commands.add_parser("band", help="list the training problems worth training on")
    sub.add_argument("config", type=Path)
    sub.add_argument("--look-at", type=int, default=2400, help="training problems to try")
    sub = commands.add_parser("compare", help="tabulate the results of an experiment")
    sub.add_argument("experiment")
    arguments = parser.parse_args(argv)
    try:
        return run(arguments)
    except (ConfigError, FileNotFoundError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


@contextlib.contextmanager
def awake() -> Iterator[None]:
    """Keep Windows from suspending the computer for as long as a run lasts.

    A run looks idle to it, and programs that are being judged when it falls asleep run out of time.
    """
    if sys.platform != "win32":
        yield
        return
    import ctypes

    continuous, system_required = 0x80000000, 0x00000001
    ctypes.windll.kernel32.SetThreadExecutionState(continuous | system_required)
    try:
        yield
    finally:
        ctypes.windll.kernel32.SetThreadExecutionState(continuous)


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
    folder = arguments.config.resolve().parent
    if arguments.command == "band":
        print(find_band(config, folder, arguments.look_at))
        return 0
    if arguments.smoke:
        config = shrink(config)
    where = places(arguments.config, config.name, arguments.seed, arguments.smoke)
    with awake():
        if config.agent.calls:
            record = execute_agent(config, arguments.seed, where, arguments.smoke, folder)
        elif config.search.propose:
            record = execute_search(config, arguments.seed, where, arguments.smoke, folder)
        elif config.method.source == "online":
            record = execute_online(config, arguments.seed, where, arguments.smoke, folder)
        else:
            record = execute(config, arguments.seed, where, arguments.smoke)
    print(f"{record['minutes']} minutes, written to {where.result}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
