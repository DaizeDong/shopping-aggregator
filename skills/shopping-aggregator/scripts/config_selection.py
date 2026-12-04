"""Which companion a run uses, and whether every command lands in the same one.

scripts/ commands take --config-dir and load the configuration through scripts/skill_config.py;
tools/ commands follow only the environment, through the companion layout
(fleet_guards.runtime.layout: SHOPPING_AGGREGATOR_CONFIG, then the proven sibling). Two rules keep
them together, and both come from this one module so the doctor, the ledger writer and the tools
cannot disagree:

1. A selection variable that is set must be usable. Discovery skips an empty value and carries on
   to the next candidate, which can be another person's companion. A Windows path pasted unquoted
   into Git Bash loses its backslashes and becomes exactly such a path. So a set-but-empty or
   set-but-missing variable is an error for every command, and the retired
   SHOPPING_AGGREGATOR_DATA_DIR is an error whenever it is set.
2. Whatever selects the companion for a scripts/ command, the environment must select the same one
   for the tools/ commands that run beside it.
"""
import os
from pathlib import Path

SKILL = "shopping-aggregator"
PREFIX = "SHOPPING_AGGREGATOR"
RETIRED = PREFIX + "_DATA_DIR"
CONFIG = PREFIX + "_CONFIG"


def environment_problem(environ=None):
    """A message for a selection variable that is set but empty or not a directory, else None."""
    environ = os.environ if environ is None else environ
    if environ.get(RETIRED) is not None:
        return "%s is retired; unset it and set %s to the companion root instead" % (RETIRED, CONFIG)
    value = environ.get(CONFIG)
    if value is None:
        return None
    if not value.strip():
        return "%s is set but empty; unset it or point it at a companion" % CONFIG
    if not Path(value).expanduser().is_dir():
        return ("%s is set but is not an existing directory; check the path (quote Windows paths "
                "or use forward slashes)" % CONFIG)
    return None


def load(config_dir=None):
    """The loaded configuration for --config-dir (or the environment and sibling), or raise.

    Raises skill_config.ConfigProblem subclasses: Uninitialized when no companion exists, which only
    read-only callers may treat as nothing to do.
    """
    import skill_config
    problem = environment_problem()
    if problem:
        raise skill_config.ConfigError(problem)
    if config_dir is not None and not str(config_dir).strip():
        raise skill_config.ConfigError("The explicit --config-dir is empty.")
    return skill_config.load_config(__file__, config_dir=config_dir)


def same_path(left, right):
    return (os.path.normcase(str(Path(left).expanduser().resolve()))
            == os.path.normcase(str(Path(right).expanduser().resolve())))


def selection_checks(root, source, environ=None):
    """(name, ok, detail) triples proving that scripts/ and tools/ commands share `root`.

    `source` is the loader's: explicit, env or sibling.
    """
    environ = os.environ if environ is None else environ
    problem = environment_problem(environ)
    checks = [("selection variables are usable", problem is None, problem or "")]
    if source == "explicit":
        value = environ.get(CONFIG)
        if value is not None and value.strip():
            checks.append(("%s agrees with --config-dir" % CONFIG, same_path(value, root),
                           "the tools that follow the environment would use another companion; "
                           "unset it or point it here"))
    elif problem is None:
        try:
            from data_store import companion_layout
            found = companion_layout().companion_root(required=False)
            detail = "the layout resolves another companion"
        except Exception as exc:  # a refusal is reported, never fallen through
            found, detail = None, str(exc).splitlines()[0]
        checks.append(("the layout resolves this companion", found is not None and same_path(found, root), detail))
    return checks
