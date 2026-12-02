#!/usr/bin/env python3
"""Verify a shopping-aggregator companion: configuration, layout, secrets hygiene and ledgers.

The configuration itself is loaded by scripts/skill_config.py against config.schema.json and its
two cross-field checks; this doctor adds what a schema cannot see: the companion is a versioned
repository of its own outside this tool tree, its top-level entries are declared in
storage.contract.json, ignore rules keep secrets/ out and data/ in, every ledger row is valid and
owned by this buyer, and the environment sends tools/ commands to the same companion. Prints one
"resolved via <source> -> <path>" line, then every check.

Exit 0: ready (local configuration and resources; live services are not checked). Exit 1: a check
failed, including a profile nobody has filled yet. Reports field paths, never the values in them.

Usage: python scripts/verify_config.py [--config-dir <dir>] [--all]
"""
import argparse
import fnmatch
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config_schema import live_run_problems, loads_strict, purchase_problems  # noqa: E402
from config_selection import load, selection_checks  # noqa: E402
from data_store import StorageError, companion_repository  # noqa: E402
import skill_config  # noqa: E402

PASS, FAIL = "PASS", "FAIL"
REPO = Path(__file__).resolve().parents[3]
# Every path the writers create under data/: one ignore rule matching any of them silently drops
# that writer's output from the companion history.
DATA_PROBES = ("data/metrics/live-runs.jsonl.d/node-a.jsonl", "data/metrics/live-runs.legacy.jsonl",
               "data/purchases.jsonl.d/node-a.jsonl", "data/cache/gh-api-cache.json")
SECRET_PROBES = ("secrets/fixture-secret.txt", "secrets/nested/fixture-secret.txt", "secrets/example-tool.env")
BASELINE = {".git", "README.md", ".gitignore", ".gitattributes", ".companion", "automation"}


def git(cfg, *args):
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    try:
        return subprocess.run(["git", "-C", str(cfg), *args], capture_output=True, text=True,
                              timeout=60, env=env)
    except (OSError, subprocess.SubprocessError):
        return None


def declared_tops():
    contract = json.loads((REPO / "storage.contract.json").read_text(encoding="utf-8"))
    return {a["path_pattern"].split("/", 1)[0] for a in contract["artifacts"]}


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
    tops = declared_tops()
    stray = sorted(e for e in os.listdir(root) if e not in BASELINE and not any(fnmatch.fnmatch(e, t) for t in tops))
    check("every top-level entry is declared in storage.contract.json", not stray,
          "%d undeclared entries" % len(stray))
    probe = git(root, "check-ignore", "--no-index", *SECRET_PROBES)
    missed = [] if probe is None else sorted(set(SECRET_PROBES) - set(probe.stdout.split()))
    check("ignore rules exclude secrets/", probe is not None and probe.returncode in (0, 1) and not missed,
          "git could not answer" if probe is None else "not ignored: %s" % ", ".join(missed))
    probe = git(root, "check-ignore", "--no-index", *DATA_PROBES)
    existing = git(root, "ls-files", "--others", "--ignored", "--exclude-standard", "--", "data")
    ignored = None if probe is None or existing is None or probe.returncode not in (0, 1) else \
        sorted(set(probe.stdout.split()) | set(existing.stdout.split()))
    check("nothing under data/ is ignored", ignored == [],
          "git could not answer" if ignored is None else "%d path(s) ignored; data/ is versioned" % len(ignored))
    for lanes, validate, owned in (("metrics/live-runs.jsonl.d", live_run_problems, False),
                                   ("purchases.jsonl.d", purchase_problems, True)):
        for path in sorted((root / "data" / lanes).glob("*.jsonl")):
            check_ledger(path, "data/%s/%s" % (lanes, path.name), validate, check, profile_id, owned)
    from fleet_guards.runtime import companion_resolver
    resolver = companion_resolver(source_root=REPO)
    for name, ok, detail in selection_checks(root, cfg.source, resolver.resolve_data_dir):
        check(name, ok, detail)
    return root, profile_id


def report(results):
    for name, ok, detail in results:
        print("  [%s] %s%s" % (PASS if ok else FAIL, name, "  -> %s" % detail if detail and not ok else ""))
    return sum(1 for _, ok, _ in results if not ok)


def main():
    ap = argparse.ArgumentParser(description="Verify a shopping-aggregator companion (CONFIG.md).")
    ap.add_argument("--config-dir", default=None)
    ap.add_argument("--all", action="store_true", help="also verify every people/<id>/ companion")
    a = ap.parse_args()
    print("Doctor for shopping-aggregator")
    results = []
    root, profile_id = doctor(a.config_dir, lambda n, ok, d="": results.append((n, ok, d)))
    failed = report(results)
    people = Path(root) / "people" if root else None
    others = sorted(p for p in people.iterdir() if p.is_dir()) if people and people.is_dir() else []
    if others:
        print("  people/: %d other companion(s)" % len(others))
    if a.all and others:
        seen = {profile_id: ["root"]} if profile_id else {}
        for other in others:
            print("-" * 60)
            print("  people/%s" % other.name)
            sub = []
            _, pid = doctor(str(other), lambda n, ok, d="": sub.append((n, ok, d)))
            failed += report(sub)
            if pid:
                seen.setdefault(pid, []).append("people/" + other.name)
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
