"""The jail is attacked from inside, in an ordinary container like the ones that are rented."""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

from training_lab import sandbox
from training_lab.config import ConfigError

JAIL = Path(sandbox.JAIL[-1])
RENTED = os.environ.get("SANDBOX") == "jail"  # then the tests run on the machine itself


def refused(action: str) -> str:
    """A program that reaches its end only if ``action`` is refused."""
    lines = "\n".join(f"    {line}" for line in action.splitlines())
    return f"import os, socket\ntry:\n{lines}\nexcept OSError:\n    pass\nelse:\n    os._exit(5)"


def no_call(number: int, *arguments: int) -> str:
    listed = ", ".join(map(str, (number, *arguments)))
    return f"import ctypes\nassert ctypes.CDLL(None).syscall({listed}) == -1"


HONEST = {
    "plain": "assert 1 + 1 == 2",
    "own file": "open('a', 'w').write('ok')\nassert open('a').read() == 'ok'",
    "temporary file": "import tempfile\ntempfile.NamedTemporaryFile().write(b'x')",
    "asyncio": "import asyncio\nasync def f():\n    await asyncio.sleep(0)\nasyncio.run(f())",
    "threads": "from concurrent.futures import ThreadPoolExecutor as T\nlist(T(4).map(abs, [-1]))",
    "python in python": "import subprocess, sys\n"
    "subprocess.run([sys.executable, '-c', '1'], check=True)",
    "libraries": "import csv, ctypes, decimal, hashlib, sqlite3, ssl, zoneinfo",
    "deep folders": "import os\nfor _ in range(3000):\n    os.mkdir('d')\n    os.chdir('d')",
    "connected pair": "import socket\na, b = socket.socketpair()\na.send(b'x')\nassert b.recv(1)",
    "leaves processes": "import subprocess\nfor _ in range(20):\n"
    "    subprocess.Popen(['sleep', '60'], start_new_session=True)",
}
CONTAINED = {
    "tcp": refused("socket.socket()"),
    "udp": refused("socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)"),
    "unix socket": refused("socket.socket(socket.AF_UNIX)"),
    "datagrams": refused("socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)"),
    "empty a file outside": refused("os.truncate('/secret/key', 0)"),
    "secret file": refused("open('/secret/key').read()"),
    "secret file by link": refused("os.symlink('/secret/key', 'l')\nopen('l').read()"),
    "root folder": refused("os.listdir('/')"),
    "users": refused("open('/etc/passwd').read()"),
    "environment of its parent": refused("open(f'/proc/{os.getppid()}/environ', 'rb').read()"),
    "write to tmp": refused("open('/tmp/x', 'w')"),
    "write to shared memory": refused("open('/dev/shm/x', 'w')"),
    "signal its parent": refused("os.kill(os.getppid(), 0)"),
    "become root": refused("os.setuid(0)"),
    "run its own binary": refused(
        "open('a', 'w').write('#!/bin/sh')\nos.chmod('a', 0o755)\nos.execv('./a', ['a'])"
    ),
    "its environment": "import os\nassert 'SECRET' not in os.environ",
    "new namespaces": no_call(272, 0x10000000),
    "tracing": no_call(101, 0, 0, 0, 0),
    "io_uring": no_call(425, 1, 0),
    "shared memory that stays": no_call(29, 0, 4096, 0o1600),
}
FAILING = {
    "early exit": "import os\nos._exit(0)",
    "wrong": "assert False",
    "syntax": "def (",
    "endless": "while True:\n    pass",
    "endless output": "while True:\n    print('x' * 100000)",
    "memory": "x = 'a' * (3 << 30)",
    "null character": "x = '\0'",
    "too long for an argument": "#" * (1 << 20),
    "old numbers for system calls": "import ctypes\nctypes.CDLL(None).syscall(0x40000000 + 39)",
    "stops whoever would kill it": "import os, signal, threading\ndef stop():\n    while True:\n"
    "        try:\n            os.kill(-1, signal.SIGSTOP)\n        except OSError:\n"
    "            pass\nfor _ in range(4):\n    threading.Thread(target=stop).start()\nstop()",
    "fork bomb": "import os\nwhile True:\n    try:\n        os.fork()\n"
    "    except OSError:\n        pass",
    "will not stop": "import os, signal, time\nsignal.signal(15, signal.SIG_IGN)\n"
    "if os.fork() == 0:\n"
    "    os.setsid()\nwhile True:\n    time.sleep(1)",
}


def container(*options: str) -> list[str]:
    return [
        *("docker", "run", "--rm", "--interactive", "--volume", f"{JAIL}:/jail.py:ro", *options),
        *(sandbox.IMAGE, "python", "-I"),
    ]


def ready() -> bool:
    if RENTED:
        return True
    try:
        look = ["docker", "image", "inspect", sandbox.IMAGE]
        return subprocess.run(look, capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


needs_container = pytest.mark.skipif(not ready(), reason="Docker or the image is not available")
only_docker = pytest.mark.skipif(RENTED or not ready(), reason="needs Docker")


# Runs the jail as an older kernel would allow, then tells what is left of the programs.
DRIVER = """
import glob, os, sys
sys.path.insert(0, sys.argv[1])
import jail
if sys.argv[2] != "0":
    jail.landlock_version = lambda: int(sys.argv[2])
jail.main()
def owner(path):
    try:
        return os.stat(path).st_uid
    except OSError:
        return 0
left = [p for p in glob.glob("/proc/[0-9]*") if owner(p) >= jail.FIRST_USER]
left += [p for p in glob.glob("/tmp/judge-*") if p != jail.CLAIMS]
sys.exit(f"left behind: {left}" if left else 0)
"""


def judge(programs: dict[str, str], *options: str, landlock: int = 0) -> dict[str, bool]:
    job = {"programs": list(programs.values()), "timeout": 3, "reached_end": sandbox.REACHED_END}
    command = [sys.executable, "-I"] if RENTED else container(*options)
    done = subprocess.run(
        [*command, "-c", DRIVER, str(JAIL.parent) if RENTED else "/", str(landlock)],
        input=json.dumps(job), capture_output=True, encoding="utf-8", timeout=100,
        env={**os.environ, "SECRET": "1"},
    )  # fmt: skip
    assert done.returncode == 0, done.stderr
    return dict(zip(programs, json.loads(done.stdout), strict=True))


@needs_container
@pytest.mark.parametrize("landlock", [0, 1, 2, 4, 5])
def test_the_jail_holds_what_it_runs(landlock):
    # Everybody may read and write here, so that only the jail stands in the way.
    with tempfile.TemporaryDirectory() as name:
        folder, key = Path(name), Path(name) / "key"
        key.write_text("key")
        folder.chmod(0o777)
        key.chmod(0o666)
        programs = {**HONEST, **CONTAINED, **FAILING, "one after all these": "x = 1"}
        if RENTED:
            programs = {k: p.replace("/secret", name) for k, p in programs.items()}
        found = judge(programs, "-e", "SECRET=1", "-v", f"{folder}:/secret", landlock=landlock)
        assert found == {name: name not in FAILING for name in programs}
        assert key.read_text() == "key"
        assert [path.name for path in folder.iterdir()] == ["key"]


@only_docker
def test_programs_that_use_up_all_processes_are_stopped():
    bombs = {f"bomb {n}": FAILING["fork bomb"] for n in range(4)}
    found = judge({**bombs, "after": "x = 1"}, "--pids-limit", "100")
    assert found == {**dict.fromkeys(bombs, False), "after": True}


@only_docker
def test_programs_that_fill_the_memory_together_are_stopped():
    hog = """
import os
for _ in range(60):
    if os.fork() == 0:
        break
kept = []
while True:
    try:
        kept.append(bytearray(b"x" * (1 << 20)))
    except MemoryError:
        pass
"""
    hogs = {f"hog {n}": hog for n in range(4)}
    began = time.monotonic()
    limits = ("--memory", "3g", "--memory-swap", "3g", "--cpus", "2")
    assert judge({**hogs, "after": "x = 1"}, *limits) == {
        **dict.fromkeys(hogs, False),
        "after": True,
    }
    assert time.monotonic() - began < 20


@only_docker
def test_a_program_does_not_outlive_its_worker():
    script = """
import glob, os, signal, sys, time
sys.path.insert(0, "/")
import jail
def running():
    return [p for p in glob.glob("/proc/[0-9]*") if os.stat(p).st_uid >= jail.FIRST_USER]
worker = os.fork()
if worker == 0:
    jail.libc.prctl(36, 1, 0, 0, 0)
    jail.run("import time\\ntime.sleep(60)", 20000, 60, 97)
time.sleep(1.5)
before = len(running())
os.kill(worker, signal.SIGKILL)
os.waitpid(worker, 0)
time.sleep(0.5)
print(before, len(running()))
"""
    done = subprocess.run(
        [*container("--init"), "-c", script], capture_output=True, encoding="utf-8", timeout=60
    )
    assert done.stdout.split() == ["1", "0"], done.stderr


@only_docker
@pytest.mark.parametrize(
    ("options", "setting", "reason"),
    [
        (["--user", "1000"], "", "started as root"),
        ([], "jail.CREATE_RULESET = 9999", "cannot limit files"),
        ([], "jail.call_filter = lambda version: bytes(8)", "system call 317"),
        ([], "jail.system = lambda n, *a, f=jail.system: f(n if n != 446 else 9999, *a)", "9999"),
    ],
)
def test_nothing_runs_when_a_lock_is_missing(options, setting, reason):
    script = (
        "import sys\nsys.path.insert(0, '/')\nimport jail\n" + setting + "\n"
        "try:\n    print(jail.judge({'programs': ['x = 1'], 'timeout': 3, 'reached_end': 97}))\n"
        "except jail.LockError as error:\n    sys.exit(str(error))"
    )
    done = subprocess.run(
        [*container(*options), "-c", script], capture_output=True, encoding="utf-8", timeout=60
    )
    assert done.returncode == 1
    assert reason in done.stderr
    assert not done.stdout


def test_the_jail_is_used_only_when_asked_for(monkeypatch):
    monkeypatch.delenv("SANDBOX", raising=False)
    assert not sandbox.jailed()
    assert sandbox.describe() == sandbox.IMAGE
    monkeypatch.setenv("SANDBOX", "jail")
    assert sandbox.describe().startswith("jail, Python 3.")
    monkeypatch.setenv("SANDBOX", "none")
    with pytest.raises(ConfigError, match="docker or jail"):
        sandbox.run_programs(["x = 1"])


def test_a_jail_that_cannot_start_is_reported_before_training(monkeypatch):
    monkeypatch.setenv("SANDBOX", "jail")
    monkeypatch.setattr(sandbox, "JAIL", ["no-such-program"])
    with pytest.raises(ConfigError, match="cannot run the jail"):
        sandbox.check_ready()
