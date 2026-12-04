#!/usr/bin/env python3
"""Verify a shopping-aggregator companion: configuration, layout, secrets hygiene and ledgers.

The configuration itself is loaded by scripts/skill_config.py against config.schema.json and its
two cross-field checks; this doctor adds what a schema cannot see: the companion is a versioned
repository of its own outside this tool tree, every file in it belongs to a node of layout.json,
ignore rules keep machine-local secrets out and every data node in, every ledger row is valid and
owned by this buyer, and the environment sends tools/ commands to the same companion. Prints one
"resolved via <source> -> <path>" line, then every check.

Exit 0: ready (local configuration and resources; live services are not checked). Exit 1: a check
failed, including a profile nobody has filled yet. Reports field paths, never the values in them.

Usage: python scripts/verify_config.py [--config-dir <dir>] [--all]
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_schema import live_run_problems, loads_strict, purchase_problems  # noqa: E402
from config_selection import load, selection_checks  # noqa: E402
from data_store import StorageError, companion_layout, companion_repository  # noqa: E402
import skill_config  # noqa: E402

PASS, FAIL = "PASS", "FAIL"
REPO = Path(__file__).resolve().parents[3]
SKELETON = {"README.md", ".gitignore", ".gitattributes", ".companion", ".skill-config.json"}
SAMPLE = {"machine": "node-a"}


def git(cfg, *args):
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    try:
        return subprocess.run(["git", "-C", str(cfg), *args], capture_output=True, text=True,
                              timeout=60, env=env)
    except (OSError, subprocess.SubprocessError):
        return None


def probe(lay, node):
    """A companion-relative sample path for a node, built from the layout (synthetic parameters)."""
    params = {name: SAMPLE.get(name, "example") for name in node.names()}
    _, rel = lay.relative(node.address, **params)
    return rel + "/example.json" if node.shape == "tree" else rel


def ignore_probes(lay):
    """(paths that must be ignored, paths that must not): local secrets, then every other node."""
    nodes = [n for n in lay.nodes.values() if n.place == "companion" and n.template and n.shape != "group"]
    local = [probe(lay, n) for n in nodes if n.section == "secrets" and n.track == "local"]
    kept = [probe(lay, n) for n in nodes if not (n.section == "secrets" and n.track == "local")]
    return local, kept


def check_ledger(path, label, validate, check, profile_id=None, owned=False):
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        check(label + " readable", False, "unreadable or not UTF-8")
        return
    bad = rows = 0
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        rows += 1
        try:
            row = loads_strict(line)
        except (ValueError, RecursionError):
            check("%s line %d" % (label, number), False, "invalid JSON")
            bad += 1
            continue
        problems = list(validate(row))
        if owned and isinstance(row, dict) and (profile_id is None or row.get("profile_id") != profile_id):
            problems.append(("profile_id", "belongs to another companion" if profile_id else
                             "ownership cannot be checked without a loadable profile"))
        blocking = [p for p in problems if len(p) == 2 or p[0] == "block"]
        for problem in blocking:
            check("%s line %d %s" % (label, number, problem[-2]), False, problem[-1])
        bad += bool(blocking)
    check("%s rows valid (%d rows)" % (label, rows), bad == 0)


def doctor(config_dir, check):
    """Check one companion; returns (root, profile_id) or (None, None) when nothing loads."""
    try:
        cfg = load(config_dir)
    except skill_config.Uninitialized as exc:
        check("companion located", False, str(exc))
        return None, None
    except skill_config.ConfigProblem as exc:
        for line in str(exc).splitlines():
            check("configuration", False, line)
        return None, None
    root, profile_id = cfg.root, cfg.get("profile", "/profile_id")
    print("  resolved via %s -> %s" % (cfg.source, root))
    check("configuration loads (schema, defaults and cross-field checks)", True)
    try:
        companion_repository(root)
        check("companion is a separate versioned repository", True)
    except StorageError as exc:
        check("companion is a separate versioned repository", False, str(exc))
    try:
        lay = companion_layout(root)
    except StorageError as exc:
        check("layout.json compiles for this companion", False, str(exc))
        return root, profile_id
    listed = git(root, "ls-files", "-co", "--exclude-standard")
    files = [] if listed is None or listed.returncode else listed.stdout.splitlines()
    unowned = sorted(f for f in files if f not in SKELETON and lay.owner(os.path.join(root, f)) is None)
    check("every companion file belongs to a layout.json node", listed is not None and not unowned,
          "git could not answer" if listed is None else "%d unowned file(s): %s" % (
              len(unowned), ", ".join(unowned[:5])))
    local, kept = ignore_probes(lay)
    answer = git(root, "check-ignore", "--no-index", *local, *kept)
    ignored = None if answer is None or answer.returncode not in (0, 1) else set(answer.stdout.split())
    missed = sorted(set(local) - (ignored or set()))
    check("ignore rules exclude machine-local secrets", ignored is not None and not missed,
          "git could not answer" if ignored is None else "not ignored: %s" % ", ".join(missed))
    dropped = sorted(set(kept) & (ignored or set()))
    check("ignore rules keep every other node versioned", ignored is not None and not dropped,
          "git could not answer" if ignored is None else "ignored: %s" % ", ".join(dropped))
    for address, validate, owned in (("observations", live_run_problems, False),
                                     ("purchases", purchase_problems, True)):
        for path, _ in sorted(lay.entries(address)):
            check_ledger(path, path.relative_to(root).as_posix(), validate, check, profile_id, owned)
    for name, ok, detail in selection_checks(root, cfg.source):
        check(name, ok, detail)
    return root, profile_id


def report(results):
    for name, ok, detail in results:
        print("  [%s] %s%s" % (PASS if ok else FAIL, name, "  -> %s" % detail if detail and not ok else ""))
    return sum(1 for _, ok, _ in results if not ok)


def main():
    ap = argparse.ArgumentParser(description="Verify a shopping-aggregator companion (CONFIG.md).")
    ap.add_argument("--config-dir", default=None)
    ap.add_argument("--all", action="store_true", help="also verify every companion in the people node")
    a = ap.parse_args()
    print("Doctor for shopping-aggregator")
    results = []
    root, profile_id = doctor(a.config_dir, lambda n, ok, d="": results.append((n, ok, d)))
    failed = report(results)
    people = companion_layout(root).path("people") if root else None
    others = sorted(p for p in people.iterdir() if p.is_dir()) if people and people.is_dir() else []
    if others:
        print("  people: %d other companion(s)" % len(others))
    if a.all and others:
        seen = {profile_id: ["root"]} if profile_id else {}
        for other in others:
            print("-" * 60)
            print("  people %s" % other.name)
            sub = []
            _, pid = doctor(str(other), lambda n, ok, d="": sub.append((n, ok, d)))
            failed += report(sub)
            if pid:
                seen.setdefault(pid, []).append("people " + other.name)
        shared = [", ".join(w) for w in seen.values() if len(w) > 1]
        failed += report([("profile_id unique across companions", not shared, "; ".join(shared) + " share one")])
    print("-" * 60)
    if failed:
        print("NOT READY: %d check(s) failed. CONFIG.md defines every field." % failed)
        return 1
    print("READY: configuration, layout and ledgers verified; live services not checked.")
    print("Sessions, MCP servers and retailers still need their own functional checks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
