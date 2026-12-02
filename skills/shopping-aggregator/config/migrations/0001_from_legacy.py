"""Legacy companion (schema 0) to schema 1.

Schema 0 kept profile.json and registry.json at the companion root, each with its own
schema_version (and registry's skill), and a forwarder's rate table at the path the profile's
forwarders[].rate_table named, usually reference/forwarder-<name>.json, carrying its own name and
schema_version. Schema 1 keeps the documents under config/, versions them by the companion stamp,
keys each rate table by its forwarder name (config/forwarders/<name>.json) and lets the table alone
say whether it is duty-inclusive, which schema 0 required the profile entry to repeat. The people/
README written by the old initializer is retired; each person's companion migrates on its own.
"""


def migrate(tree, ctx):
    out = {path: value for path, value in tree.items()
           if path not in ("profile.json", "registry.json", "people/README.md")
           and not (path.startswith("reference/forwarder-") and path.endswith(".json"))}
    tables = {}
    for path, table in tree.items():
        if path.startswith("reference/forwarder-") and path.endswith(".json") and isinstance(table, dict):
            table = dict(table)
            name = table.pop("name", None) or path[len("reference/forwarder-"):-len(".json")]
            table.pop("schema_version", None)
            tables[path] = name
            out["config/forwarders/%s.json" % name] = table
    profile = tree.get("profile.json")
    if isinstance(profile, dict):
        profile = {k: v for k, v in profile.items() if k != "schema_version"}
        forwarders = []
        for item in profile.get("forwarders") or []:
            if isinstance(item, dict):
                item = {k: v for k, v in item.items() if k not in ("rate_table", "duty_inclusive")}
            forwarders.append(item)
        if "forwarders" in profile:
            profile["forwarders"] = forwarders
        out["config/profile.json"] = profile
    registry = tree.get("registry.json")
    if isinstance(registry, dict):
        out["config/registry.json"] = {k: v for k, v in registry.items() if k not in ("schema_version", "skill")}
    return out
