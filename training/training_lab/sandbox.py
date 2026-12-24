"""Run code written by a model, away from this machine.

Generated programs are untrusted: each batch runs in a throwaway container with no network, no
writable disk beyond a small scratch area, no privileges, and limits on memory, processes and time.

Docker cannot be started inside a rented container. There, and only when ``SANDBOX=jail`` asks for
it, ``jail.py`` locks the programs in with the means of the kernel. It is never chosen on its own.
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .config import ConfigError

# Pinned by digest: the interpreter that judges a program is part of the measurement.
IMAGE = "python:3.12-slim@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14"
TIMEOUT = 4
BATCH = 48
# Containers at a time, with four processors each.
CONTAINERS = 3
# Starting a container fails now and then. A batch without verdicts is judged again.
TRIES = 3

# A program passes only by exiting with this status, which it reaches after its tests. Exiting early
# with status 0 is therefore a failure, as it should be.
REACHED_END = 97

# Output is discarded, memory is limited per program, and whatever a program leaves running is
# killed, so that one bad program can neither stop the batch nor change the verdict on the next one.
RUNNER = """
import concurrent.futures, json, os, resource, signal, subprocess, sys, tempfile
job = json.load(sys.stdin)
resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
def run(program):
    source = program + "\\nimport os\\nos._exit(" + str(job["reached_end"]) + ")\\n"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        try:
            child = subprocess.Popen([sys.executable, "-I", "-c", source], cwd=folder,
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
        except (OSError, ValueError):
            return False
        try:
            return child.wait(job["timeout"]) == job["reached_end"]
        except subprocess.TimeoutExpired:
            return False
        finally:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    print(json.dumps(list(pool.map(run, job["programs"]))))
"""

COMMAND = [
    *("docker", "run", "--rm", "--interactive", "--network", "none", "--read-only"),
    *("--tmpfs", "/tmp:size=64m,noexec", "--memory", "3g", "--memory-swap", "3g"),  # noqa: S108
    *("--cpus", "4", "--pids-limit", "128", "--cap-drop", "ALL"),
    *("--security-opt", "no-new-privileges", "--user", "65534:65534"),
    *("--init", IMAGE, "python", "-I", "-c", RUNNER),
]

JAIL = [sys.executable, "-I", str(Path(__file__).with_name("jail.py"))]


def jailed() -> bool:
    kind = os.environ.get("SANDBOX", "docker")
    if kind not in ("docker", "jail"):
        raise ConfigError(f"SANDBOX is {kind!r}; it can be docker or jail")
    return kind == "jail"


def describe() -> str:
    """What judged the programs, for the record of a run."""
    if jailed():
        return f"jail, Python {platform.python_version()}"
    return IMAGE


def check_ready() -> None:
    """Fail before any training starts when programs could not be judged afterwards."""
    try:
        if run_programs(["assert 1 + 1 == 2", "assert False", "raise SystemExit(0)"]) != [
            True,
            False,
            False,
        ]:
            raise ConfigError("the sandbox does not judge programs correctly")
    except (OSError, subprocess.SubprocessError) as error:
        detail = (getattr(error, "stderr", None) or str(error)).strip()
        kind = "jail" if jailed() else "Docker sandbox; is Docker started?"
        raise ConfigError(f"cannot run the {kind} {detail}") from error


def run_programs(programs: list[str]) -> list[bool]:
    """Whether each program ran to its end, tests included."""

    # Dealt out like cards: endless loops tend to come from the same problem, and would otherwise
    # all wait in one container.
    count = max(1, -(-len(programs) // BATCH))

    def run(start: int) -> list[bool]:
        batch = programs[start::count]
        job = {"programs": batch, "timeout": TIMEOUT, "reached_end": REACHED_END}
        for number in range(1, TRIES + 1):
            try:
                done = subprocess.run(  # noqa: S603
                    JAIL if jailed() else COMMAND,
                    # The jail does not get to see the keys that a run may hold.
                    env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"} if jailed() else None,
                    input=json.dumps(job),
                    capture_output=True,
                    check=True,
                    encoding="utf-8",
                    timeout=120 + TIMEOUT * len(batch),
                )
                break
            except subprocess.SubprocessError:
                if number == TRIES:
                    raise
                time.sleep(2 * number)
        verdicts = json.loads(done.stdout)
        if len(verdicts) != len(batch):
            raise ConfigError("the sandbox returned the wrong number of results")
        return verdicts

    with ThreadPoolExecutor(CONTAINERS) as pool:
        results = [False] * len(programs)
        for start, verdicts in enumerate(pool.map(run, range(count if programs else 0))):
            results[start::count] = verdicts
        return results
