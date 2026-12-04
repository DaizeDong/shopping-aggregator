#!/usr/bin/env python3
"""Append to, or check, a config root's run ledgers: the only writer for both.

    python scripts/ledger.py append live-runs --row-file - --config-dir <root>   (the row on stdin)
    python scripts/ledger.py append purchases --row-file <file outside this repository>
    python scripts/ledger.py append live-runs --row '{"domain": ...}'   (POSIX shells only)
    python scripts/ledger.py check [live-runs|purchases|all] [--config-dir <root>]

The ledgers are the layout.json nodes `observations` (live-runs: what a run observed about sources)
and `purchases` (every order action taken on the buyer's instruction), today data/observations/ and
data/purchases/ in the companion. Each is a collection of per-machine lanes: a write appends to this
machine's <CLAUDE_MACHINE_ID>.jsonl (an unset id refuses the write; there is no default lane) and
check reads every lane, the legacy lane included. The companion is selected
exactly as the loader selects it (--config-dir, SHOPPING_AGGREGATOR_CONFIG, then the proven sibling;
scripts/skill_config.py), and the write is refused when the environment would send the tools/
commands to a different companion (scripts/config_selection.py). Environment variables do not survive between an
agent's tool calls, so a run that is not about the default root passes the same --config-dir to
every command.

Reading degrades; writing fails closed. A row is validated against scripts/config_schema.py before
anything is opened, and the writer refuses even what the checker only warns about. A purchase row
must name the selected companion's profile /profile_id itself: the writer never fills it in, because a default
would file one person's order under whichever root happened to be selected. Writes go through
scripts/data_store.py, which keeps the destination inside a separate versioned companion outside
this repository (path checks only, no runtime visibility proof) and
replaces the file atomically, under a lock kept in that repository's git directory, so concurrent
appends cannot drop each other's rows. Rows are read and written as UTF-8 whatever the console's
code page, and the three characters that str.splitlines() treats as line breaks are escaped, so
every row stays one line for every reader. There is no fallback location: a refused row is
reported in the reply instead (SKILL.md Step 7).
"""
import argparse
import ctypes
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time

from machine_role import machine_id

REPO = Path(__file__).resolve().parents[3]
from config_schema import live_run_problems, loads_strict, purchase_problems  # noqa: E402
from config_selection import load, selection_checks  # noqa: E402
from data_store import (StorageError, atomic_writer, checked_companion_path, companion_layout,  # noqa: E402
                        companion_staging, git_dir_of)
import skill_config  # noqa: E402

LEDGERS = {
    "live-runs": ("observations", live_run_problems),
    "purchases": ("purchases", purchase_problems),
}
LINE_BREAKS = {" ": "\\u2028", " ": "\\u2029", "\u0085": "\\u0085"}


class Refused(ValueError):
    """The row or its destination is not acceptable; nothing was written."""


def _alive(pid):
    """Whether a process exists, without signalling it (os.kill would terminate it on Windows)."""
    if pid <= 0:
        return False
    if os.name == "nt":
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.OpenProcess.argtypes = (ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong)
        kernel32.GetExitCodeProcess.argtypes = (ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong))
        kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() == 5  # ERROR_ACCESS_DENIED: it exists, we may not look
        try:
            code = ctypes.c_ulong()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return True
            return code.value == 259  # STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class LedgerLock:
    """One writer at a time per ledger, for every process on this machine.

    The store replaces the ledger atomically, so a lock on the ledger itself would guard an inode
    that the write swaps out. The lock is an O_EXCL file in the repository's own git directory, the
    one place every writer of that ledger shares whatever its temp directory is. It records the
    holder's PID: a lock whose holder has exited is taken over at once, and any lock older than
    `stale` seconds is taken over too, well before a waiting writer gives up at `timeout`.
    """

    def __init__(self, target, git_dir, timeout=180.0, stale=90.0):
        digest = hashlib.sha256(os.path.normcase(str(target)).encode("utf-8")).hexdigest()[:24]
        self.path = Path(git_dir) / ("shopping-aggregator-ledger-%s.lock" % digest)
        self.timeout, self.stale = timeout, stale

    def _abandoned(self):
        try:
            age = time.time() - self.path.stat().st_mtime
            holder = int(self.path.read_text(encoding="ascii").strip() or "0")
        except (OSError, ValueError):
            return False
        return age > self.stale or (age > 2.0 and not _alive(holder))

    def __enter__(self):
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                handle = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(handle, str(os.getpid()).encode("ascii"))
                os.close(handle)
                return self
            except FileExistsError:
                if self._abandoned():
                    try:
                        self.path.unlink()
                    except FileNotFoundError:
                        pass
                    continue
                if time.monotonic() > deadline:
                    raise StorageError("another writer still holds the ledger lock: %s" % self.path)
                time.sleep(0.05)

    def __exit__(self, *exc_info):
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass


def selected(config_dir):
    """(root, source, profile_id) of the loaded companion; raises StorageError when it does not load."""
    try:
        cfg = load(config_dir)
    except skill_config.ConfigProblem as exc:
        raise StorageError(str(exc)) from None
    return cfg.root, cfg.source, cfg.get("profile", "/profile_id")


def checked_layout(root, source):
    """The layout bound to the loaded companion, after the selection checks."""
    for name, ok, detail in selection_checks(root, source):
        if not ok:
            raise StorageError("%s: %s" % (name, detail))
    return companion_layout(root)


def read_row(row_text, row_file):
    if row_text is not None:
        text = row_text
    elif row_file == "-":
        text = sys.stdin.buffer.read().decode("utf-8-sig")
    else:
        path = Path(row_file).resolve()
        if path.is_relative_to(REPO.resolve()):
            raise Refused("the row file is inside the public tool repository; write rows to stdin or to a "
                          "file outside it, and delete this copy")
        text = path.read_text(encoding="utf-8-sig")
    try:
        row = loads_strict(text)
    except (ValueError, RecursionError) as exc:
        raise Refused("the row is not valid strict JSON") from exc
    if not isinstance(row, dict):
        raise Refused("a ledger row must be a JSON object")
    return row


def encode_row(row):
    line = json.dumps(row, ensure_ascii=False, allow_nan=False)
    for char, escaped in LINE_BREAKS.items():
        line = line.replace(char, escaped)
    return (line + "\n").encode("utf-8")


def append(kind, row, config_dir):
    address, validate = LEDGERS[kind]
    row = dict(row)
    if row.get("ts") is None or row.get("ts") == "":
        row["ts"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    problems = validate(row)
    if problems:
        raise Refused("row does not conform: " + "; ".join("%s %s" % (p[-2], p[-1]) for p in problems))
    root, how, profile_id = selected(config_dir)
    if kind == "purchases" and row["profile_id"] != profile_id:
        raise Refused("the row's profile_id is not the selected companion's; select that person's "
                      "companion with --config-dir")
    os.environ["CLAUDE_MACHINE_ID"] = machine_id()  # the layout binds the lane from it; HKCU counts too
    try:
        target = checked_layout(root, how).write_path(address)
    except ValueError as exc:  # a LayoutError, such as a machine id outside the lane pattern
        raise StorageError(str(exc)) from None
    target = checked_companion_path(target, root)
    with LedgerLock(target, git_dir_of(root)):
        existing = target.read_bytes() if target.is_file() else b""
        if existing and not existing.endswith(b"\n"):
            existing += b"\n"
        with atomic_writer(target, companion_staging(root), binary=True) as stream:
            stream.write(existing + encode_row(row))
    print("appended 1 %s row -> %s (companion resolved via %s)" % (kind, target, how))


def check(kind, config_dir):
    try:
        cfg = load(config_dir)
    except skill_config.Uninitialized:
        print("  no companion resolved: nothing to check (uninitialized)")
        return 0
    except skill_config.ConfigProblem as exc:
        raise StorageError(str(exc)) from None
    root, profile_id = cfg.root, cfg.get("profile", "/profile_id")
    print("  resolved via %s -> %s" % (cfg.source, root))
    failed = 0
    lay = companion_layout(root)
    for name in (LEDGERS if kind == "all" else [kind]):
        address, validate = LEDGERS[name]
        paths = sorted(path for path, _ in lay.entries(address))
        if not paths:
            print("  [SKIP] %s: no ledger yet" % name)
            continue
        for path in paths:
            failed += check_lane(name, path, validate, profile_id)
    return 1 if failed else 0


def check_lane(name, path, validate, profile_id):
    """Check one machine's lane; returns the number of invalid rows (1 when unreadable)."""
    label = "%s[%s]" % (name, path.stem)
    rows = bad = 0
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        print("  [FAIL] %s: unreadable or not UTF-8" % label)
        return 1
    for number, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        rows += 1
        try:
            row = loads_strict(line)
            problems = [p for p in validate(row) if len(p) == 2 or p[0] == "block"]
        except (ValueError, RecursionError):
            row, problems = None, [("row", "invalid JSON")]
        if name == "purchases" and isinstance(row, dict) and (profile_id is None
                                                               or row.get("profile_id") != profile_id):
            problems.append(("profile_id", "belongs to another config root" if profile_id else
                             "ownership cannot be checked without a valid profile /profile_id"))
        for problem in problems:
            print("  [FAIL] %s line %d %s: %s" % (label, number, problem[-2], problem[-1]))
        bad += bool(problems)
    print("  [%s] %s: %d rows, %d invalid" % ("PASS" if not bad else "FAIL", label, rows, bad))
    return bad


def main():
    ap = argparse.ArgumentParser(description="Append to or check the run ledgers (reference/ledgers.md).")
    sub = ap.add_subparsers(dest="command", required=True)
    add = sub.add_parser("append")
    add.add_argument("ledger", choices=sorted(LEDGERS))
    source = add.add_mutually_exclusive_group(required=True)
    source.add_argument("--row", help="the row as JSON text (POSIX shells; PowerShell 5 strips its quotes)")
    source.add_argument("--row-file", help="a JSON file outside this repository, or - for stdin")
    add.add_argument("--config-dir", default=None)
    chk = sub.add_parser("check")
    chk.add_argument("ledger", nargs="?", default="all", choices=sorted(LEDGERS) + ["all"])
    chk.add_argument("--config-dir", default=None)
    a = ap.parse_args()
    if a.command == "check":
        try:
            return check(a.ledger, a.config_dir)
        except (StorageError, ValueError, OSError, RuntimeError) as exc:
            print("ERROR: %s" % exc)
            return 1
    try:
        append(a.ledger, read_row(a.row, a.row_file), a.config_dir)
        return 0
    except (StorageError, ValueError, OSError, RuntimeError) as exc:
        print("REFUSED: %s" % exc)
        print("Nothing was written. Fix an invalid row and append again; otherwise report the row in "
              "the reply (SKILL.md Step 7).")
        return 1


if __name__ == "__main__":
    sys.exit(main())
