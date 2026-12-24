"""Judge programs where Docker cannot be started, as inside a rented container.

Run by ``sandbox.py`` as root, with a job on standard input. Every program gets a user id that
nothing else uses, and before it starts its process gives up, for good:

- files: it reads the Python installation and system libraries, and writes only to its own empty
  folder (Landlock);
- the network: it cannot create a socket, only pairs that are connected to each other, and neither
  can it trace processes, mount or load anything into the kernel (seccomp);
- everything else in reach: no privileges, no environment, and limits on memory, processes and time.

A lock that cannot be put in place ends the batch with an error. Nothing runs half locked.

Weaker than the Docker sandbox in two ways. Disk space is limited per file and not in total. The
memory of a program with all its processes is only looked at every 50 ms, so for a moment it can use
more than its share, and on a machine without room for that the time limit can come late. In both,
a program that exploits a fault in the kernel gets out. Programs that write to /tmp by name, or that
need shared memory as ``multiprocessing`` does, fail here and not there. Where permissions allow it,
a program can see that a file outside its folder exists, with its size and dates, but not read it.

Only the standard library is used, because this file runs in an interpreter of its own.
"""

from __future__ import annotations

import ctypes
import fcntl
import json
import os
import platform
import pwd
import random
import resource
import select
import signal
import struct
import sys
import tempfile
import time

WORKERS = 4
MEMORY = 512 << 20  # of one process
SHARE = 768 << 20  # of a program with all it starts, a quarter of the container in ``sandbox.py``
FIRST_USER = 20_000  # with the killers, below 65536, the most that a container may have
USERS = 20_000
CLAIMS = "/tmp/judge-users"  # noqa: S108

libc = ctypes.CDLL(None, use_errno=True)


class LockError(Exception):
    """A program could not be locked in, so nothing may run."""


def system(number: int, *arguments: object) -> int:
    result = libc.syscall(ctypes.c_long(number), *arguments)
    if result < 0:
        error = ctypes.get_errno()
        raise LockError(f"system call {number}: {os.strerror(error)}")
    return result


# Files

CREATE_RULESET, ADD_RULE, RESTRICT_SELF = 444, 445, 446
EXECUTE, WRITE, READ, LIST = 1 << 0, 1 << 1, 1 << 2, 1 << 3
TRUNCATE = 1 << 14
# Rights that each version of Landlock knows, as the number of the highest bit plus one.
RIGHTS = {1: 13, 2: 14, 3: 15, 4: 15, 5: 16}
# System tools are readable as well. Whatever a program starts inherits all of its locks.
LIBRARIES = ("/bin", "/lib", "/lib64", "/usr/bin", "/usr/lib", "/usr/lib64", "/usr/share/zoneinfo")
SINGLE_FILES = ("/etc/ld.so.cache", "/etc/localtime")
DEVICES = ("/dev/null", "/dev/zero", "/dev/random", "/dev/urandom")


def landlock_version() -> int:
    try:
        return system(CREATE_RULESET, None, ctypes.c_size_t(0), ctypes.c_uint32(1))
    except LockError as error:
        raise LockError(f"this kernel cannot limit files with Landlock ({error})") from error


def lock_files(python: str, folder: str) -> None:
    version = landlock_version()
    every = (1 << RIGHTS[min(version, max(RIGHTS))]) - 1
    # From version 4 on TCP can be refused here as well, and from 6 on signals to other programs.
    rules = struct.pack("QQQ", every, 3 if version >= 4 else 0, 3 if version >= 6 else 0)
    ruleset = system(CREATE_RULESET, rules, ctypes.c_size_t(len(rules)), ctypes.c_uint32(0))

    def allow(path: str, rights: int) -> None:
        try:
            place = os.open(path, os.O_PATH | os.O_CLOEXEC)
        except FileNotFoundError:
            return
        rule = struct.pack("=Qi", rights & every, place)
        system(ADD_RULE, ctypes.c_int(ruleset), ctypes.c_int(1), rule, ctypes.c_uint32(0))
        os.close(place)

    for path in (python, *LIBRARIES):
        allow(path, EXECUTE | READ | LIST)
    for path in SINGLE_FILES:
        allow(path, READ)
    for path in DEVICES:
        allow(path, READ | WRITE | TRUNCATE)
    # Its own folder, except for running files from there and making devices.
    allow(folder, every & ~(EXECUTE | 1 << 6 | 1 << 11))
    system(RESTRICT_SELF, ctypes.c_int(ruleset), ctypes.c_uint32(0))
    os.close(ruleset)


# System calls, by their numbers on x86-64

X86_64 = 0xC000003E
CLONE, CLONE3 = 56, 435
SOCKETPAIR, TRUNCATE_BY_NAME = 53, 76
NEW_NAMESPACES = 0x7E020080
REFUSED = (
    *(41, 42, 49, 50),  # socket, connect, bind, listen
    *(101, 310, 311, 312, 438),  # ptrace, process_vm_readv and _writev, kcmp, pidfd_getfd
    *(425, 426, 427),  # io_uring, which can open sockets out of sight of this filter
    *(155, 161, 165, 166, 272, 308),  # pivot_root, chroot, mount, umount2, unshare, setns
    *(428, 429, 430, 431, 432, 433, 442),  # the newer calls for mounting
    *(303, 304),  # files by handle
    *(135, 163, 164, 167, 168, 169, 170, 171, 172, 173, 179, 227),  # settings of the machine
    *(103, 175, 176, 246, 313, 320),  # kernel log, modules and kexec
    *(248, 249, 250, 298, 321, 323),  # keys, perf_event_open, bpf, userfaultfd
    *(29, 64, 68, 240),  # shared memory, semaphores and queues, which outlive the program
)


def call_filter(version: int) -> bytes:
    """The filter as the kernel reads it: load a word, compare it, return a decision."""
    load, equal, at_least, any_bit, keep_bits, give = 0x20, 0x15, 0x35, 0x45, 0x54, 0x06
    allow, kill = 0x7FFF0000, 0x80000000

    def refuse(error: int) -> int:
        return 0x00050000 | error

    steps = [(load, 0, 0, 4), (equal, 1, 0, X86_64), (give, 0, 0, kill)]
    steps += [(load, 0, 0, 0), (at_least, 0, 1, 0x40000000), (give, 0, 0, kill)]
    # Before version 3 Landlock lets a program empty a file outside its folder by name.
    for number in (*REFUSED, *((TRUNCATE_BY_NAME,) if version < 3 else ())):
        steps += [(equal, 0, 1, number), (give, 0, 0, refuse(1))]
    # clone3 keeps its flags where a filter cannot look. Told that it does not exist, the C library
    # uses clone.
    steps += [(equal, 0, 1, CLONE3), (give, 0, 0, refuse(38))]
    # Of the pairs only connected streams: a datagram could be addressed to a socket outside.
    steps += [(equal, 0, 7, SOCKETPAIR), (load, 0, 0, 16), (equal, 0, 4, 1), (load, 0, 0, 24)]
    steps += [(keep_bits, 0, 0, 0xF), (equal, 0, 1, 1), (give, 0, 0, allow)]
    steps += [(give, 0, 0, refuse(1))]
    steps += [(equal, 0, 3, CLONE), (load, 0, 0, 16), (any_bit, 0, 1, NEW_NAMESPACES)]
    steps += [(give, 0, 0, refuse(1)), (give, 0, 0, allow)]
    return b"".join(struct.pack("HBBI", *step) for step in steps)


def lock_calls() -> None:
    code = call_filter(landlock_version())
    held = ctypes.create_string_buffer(code, len(code))
    program = struct.pack("HxxxxxxP", len(code) // 8, ctypes.addressof(held))
    system(317, ctypes.c_uint(1), ctypes.c_uint(0), program)


# One program


def lock(user: int, python: str, folder: str, seconds: int) -> None:
    """Give up everything the program must not have. Called in its own process, before it starts."""
    limits = {
        resource.RLIMIT_AS: MEMORY,
        resource.RLIMIT_NPROC: 64,
        resource.RLIMIT_FSIZE: 32 << 20,
        resource.RLIMIT_NOFILE: 256,
        resource.RLIMIT_CORE: 0,
        resource.RLIMIT_CPU: 4 * seconds,
    }
    if libc.prctl(38, 1, 0, 0, 0):  # no program started from here on can gain privileges
        raise LockError("privileges cannot be given up")
    lock_files(python, folder)
    os.setgroups([])
    os.setresgid(user, user, user)
    os.setresuid(user, user, user)
    for kind, limit in limits.items():
        resource.setrlimit(kind, (limit, limit))
    lock_calls()


def fork() -> int:
    """Fork, and wait when a program beside this one has used up the processes of the container."""
    for _ in range(300):
        try:
            return os.fork()
        except BlockingIOError:
            time.sleep(0.1)
    raise LockError("no room for another process")


def start(source: str, user: int, folder: str, seconds: int) -> int:
    """Start one locked program and return its process id."""
    # The new process holds a copy of the killer's pipe until it runs the program. That is wanted: a
    # killer set off earlier would find nothing that runs as the program's user yet.
    python = os.path.realpath(sys.base_prefix)
    told, tell = os.pipe2(os.O_CLOEXEC)
    pid = fork()
    if pid == 0:
        try:
            os.setsid()
            nothing = os.open("/dev/null", os.O_RDWR)
            for stream in (0, 1, 2):
                os.dup2(nothing, stream)
            os.chdir(folder)
            with open("/proc/self/oom_score_adj", "w") as score:
                score.write("1000")
            lock(user, python, folder, seconds)
            home = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": folder, "TMPDIR": folder}
            interpreter = os.path.realpath(sys.executable)
            os.execve(interpreter, [interpreter, "-I", "-c", source], home)  # noqa: S606
        except BaseException as error:
            os.write(tell, f"{type(error).__name__}: {error}".encode()[:500] or b"unknown")
        finally:
            os._exit(1)
    os.close(tell)
    with os.fdopen(told, "rb") as pipe:
        trouble = pipe.read().decode(errors="replace")  # empty once the program has started
    if trouble:
        os.waitpid(pid, 0)
        raise LockError(trouble)
    return pid


def make_killer(user: int) -> tuple[int, int]:
    """A process that waits to kill everything that runs as ``user``, and the pipe that sets it off.

    It exists before the program does, so that a program that uses up all processes cannot prevent
    it, and it also acts when the worker dies. It takes the program's id only as its effective one:
    enough to signal the program, while the program has no right to signal or to stop it.
    """
    wait, tell = os.pipe()
    pid = fork()
    if pid == 0:
        status = 1
        try:
            os.setsid()
            os.close(tell)
            os.read(wait, 1)  # returns when the other end is closed, by whatever cause
            os.setresuid(user + USERS, user, user + USERS)
            os.kill(-1, signal.SIGKILL)
            status = 0
        except ProcessLookupError:
            status = 0
        finally:
            os._exit(status)
    os.close(wait)
    return pid, tell


def memory_of(user: int) -> int:
    """Bytes held by everything that runs as ``user``. What processes share counts for each."""
    pages = 0
    for name in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{name}").st_uid == user:
                with open(f"/proc/{name}/statm") as sizes:
                    pages += int(sizes.read().split()[1])
        except OSError:  # it has ended meanwhile
            continue
    return pages * resource.getpagesize()


def end_all(user: int, killer: int, tell: int) -> None:
    """Set off the killer and wait until everything the program started is gone.

    The worker adopts processes whose parents have died, so that none can hide by letting go.
    """
    os.close(tell)
    if os.waitpid(killer, 0)[1] != 0:  # perhaps ended itself when memory ran out
        killer, tell = make_killer(user)
        os.close(tell)
        if os.waitpid(killer, 0)[1] != 0:
            raise LockError("a program could not be stopped")
    for _ in range(2000):
        try:
            while os.waitpid(-1, os.WNOHANG)[0]:
                pass
        except ChildProcessError:
            return
        time.sleep(0.01)
    raise LockError("a program did not end")


def remove(folder: str) -> None:
    """Delete what a program left. ``rm`` copes with trees too deep for ``shutil.rmtree``."""
    pid = fork()
    if pid == 0:
        try:
            os.execv("/bin/rm", ["rm", "-rf", "--", folder])  # noqa: S606
        finally:
            os._exit(1)
    if os.waitpid(pid, 0)[1] != 0:
        raise LockError(f"{folder} could not be deleted")


def can_be_passed(source: str) -> bool:
    """Whether Linux takes the program as an argument. If not, that is a fault of the program."""
    try:
        return "\0" not in source and len(source.encode()) < 128 << 10
    except UnicodeEncodeError:
        return False


def run(program: str, user: int, seconds: int, reached_end: int) -> bool:
    """Whether the program got to its end in time."""
    source = f"{program}\nimport os\nos._exit({reached_end})\n"
    if not can_be_passed(source):
        return False
    killer, tell = make_killer(user)
    folder = ""
    try:
        folder = tempfile.mkdtemp(prefix="judge-")
        os.chown(folder, user, user)
        pid = start(source, user, folder, seconds)
        watch = os.pidfd_open(pid)
        waiting = select.poll()
        waiting.register(watch, select.POLLIN)
        late = time.monotonic() + seconds
        while not (ended := bool(waiting.poll(50))):
            if time.monotonic() > late or memory_of(user) > SHARE:
                break
        os.close(watch)
        status = os.waitpid(pid, 0)[1] if ended else None
        return status is not None and os.waitstatus_to_exitcode(status) == reached_end
    finally:
        end_all(user, killer, tell)
        if folder:
            remove(folder)


# A batch


def claim_user() -> tuple[int, int]:
    """A user id that no other worker on this machine holds, and the lock that keeps it so."""
    os.makedirs(CLAIMS, mode=0o700, exist_ok=True)
    if os.stat(CLAIMS).st_uid != 0:
        raise LockError(f"{CLAIMS} belongs to somebody else")
    # Limits on processes count a user across containers, so two of them should not start alike.
    first = random.randrange(USERS)  # noqa: S311
    known = {entry.pw_uid - FIRST_USER for entry in pwd.getpwall()}
    for number in ((first + step) % USERS for step in range(USERS)):
        if {number, number + USERS} & known:  # somebody else's processes would be killed
            continue
        held = os.open(f"{CLAIMS}/{number}", os.O_CREAT | os.O_RDWR | os.O_CLOEXEC, 0o600)
        try:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return FIRST_USER + number, held
        except BlockingIOError:
            os.close(held)
    raise LockError("no free user id")


def work(job: dict, tasks: int, results: int) -> None:
    """Take programs until none is left. Runs in a process of its own with a single thread."""
    libc.prctl(36, 1, 0, 0, 0)  # adopt orphans, see ``end_all``
    user, _held = claim_user()
    while number := os.read(tasks, 4):
        index = int.from_bytes(number, "little")
        try:
            passed = run(job["programs"][index], user, job["timeout"], job["reached_end"])
            line = {"index": index, "passed": passed}
        except Exception as error:
            line = {"error": f"{type(error).__name__}: {error}"[:400]}
        os.write(results, (json.dumps(line) + "\n").encode())
        if "error" in line:
            return


def judge(job: dict) -> list[bool]:
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise LockError("only Linux on x86-64 is supported")
    if os.getuid() != 0:
        raise LockError("it has to be started as root, to give every program a user of its own")
    tasks, give = os.pipe()
    collect, results = os.pipe()
    count = len(job["programs"])
    os.write(give, b"".join(index.to_bytes(4, "little") for index in range(count)))
    os.close(give)
    for _ in range(min(WORKERS, count)):
        if fork() == 0:
            try:
                os.close(collect)
                work(job, tasks, results)
            finally:
                os._exit(0)
    os.close(results)
    with os.fdopen(collect, encoding="utf-8") as lines:
        found = [json.loads(line) for line in lines]
    for line in found:
        if "error" in line:
            raise LockError(line["error"])
    verdicts = {line["index"]: line["passed"] for line in found}
    if len(verdicts) != count:
        raise LockError("a worker ended early")
    return [verdicts[index] for index in range(count)]


def main() -> None:
    try:
        print(json.dumps(judge(json.load(sys.stdin))))
    except LockError as error:
        sys.exit(f"programs cannot be locked in: {error}")


if __name__ == "__main__":
    main()
