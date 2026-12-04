"""Schema 1 to 2: the per-machine ledger lanes move to the layout.json collections.

Schema 1 kept each ledger as a directory of lanes, data/metrics/live-runs.jsonl.d/<machine>.jsonl and
data/purchases.jsonl.d/<machine>.jsonl. Schema 2 names them by what they hold: data/observations/
and data/purchases/, one <machine>.jsonl per lane. A lane whose name is a canonical machine id keeps
it; any other name (one written before machine ids existed, or by hand) says nothing reliable about
its writer and becomes the legacy lane. Rows move unchanged. Two lanes can never reach one file: a
second legacy lane, or a target that already exists, stops the migration.
"""
import re

LEDGERS = (("data/metrics/live-runs.jsonl.d/", "data/observations/"),
           ("data/purchases.jsonl.d/", "data/purchases/"))
MACHINE = re.compile(r"[a-z0-9][a-z0-9-]*")


def migrate(tree, ctx):
    out = dict(tree)
    for old, new in LEDGERS:
        for path in sorted(p for p in tree if p.startswith(old) and p.endswith(".jsonl")):
            lane = path[len(old):-len(".jsonl")]
            if "/" in lane:
                continue
            target = new + (lane if MACHINE.fullmatch(lane) and lane != "legacy" else "legacy") + ".jsonl"
            if target in out:
                raise ValueError("two lanes would land on %s; reconcile them by hand, then rerun" % target)
            out[target] = out.pop(path)
    return out
