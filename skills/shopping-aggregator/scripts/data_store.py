"""Where runtime DATA goes: companion paths by layout.json address, and the atomic writer.

Code names a node (`observations`, `purchases`, `activity-cache`) and layout.json decides where it
lives; fleet_guards.runtime.layout resolves it against the companion with no in-repository fallback.
Runtime writes carry no PRIVATE visibility proof. A companion write is refused only by cheap path
checks: the companion is a versioned repository of its own outside this public tool tree, and the
destination stays inside it, outside Git metadata and nested repositories, and free of filesystem
aliases. Commit-time Guards hooks keep the companion's history out of public remotes.
"""
from contextlib import contextmanager
import os
from pathlib import Path
import stat
import subprocess
import uuid

TOOL_ROOT = Path(__file__).resolve().parents[3]
SKILL = "shopping-aggregator"


class StorageError(RuntimeError):
    """No companion output location could be established."""


def companion_layout(config_dir=None):
    """The compiled layout.json bound to the selected companion (--config-dir, the environment, the sibling).

    A selection variable that is set but empty or missing would let discovery fall through to the
    next candidate, possibly another person's companion, so it is refused first.
    """
    from config_selection import environment_problem
    problem = environment_problem()
    if problem:
        raise StorageError(problem)
    try:
        from fleet_guards.runtime import layout
    except ImportError as exc:
        raise ImportError('fleet_guards is not installed; run: pip install -e "$(git config --get fleet.guards)"') from exc
    try:
        return layout(source_root=TOOL_ROOT, companion=config_dir)
    except (ValueError, RuntimeError, OSError) as exc:
        raise StorageError(str(exc)) from None


def _plain_path(path):
    """Refuse aliases before resolution can hide them, including Windows junctions."""
    for node in (*reversed(path.parents), path):
        try:
            info = node.lstat()
        except FileNotFoundError:
            continue
        if (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400
                or stat.S_ISREG(info.st_mode) and info.st_nlink != 1):
            raise StorageError("Companion storage path contains a filesystem alias")


def companion_repository(path):
    """The nearest enclosing directory with a `.git` entry, found without running git.

    Raises StorageError when the path is not in a versioned repository, or when that repository
    is this tool repository or contains it.
    """
    path = Path(path).expanduser().absolute()
    _plain_path(path)
    path = path.resolve()
    for candidate in (path, *path.parents):
        if os.path.lexists(candidate / ".git"):
            if candidate.is_relative_to(TOOL_ROOT) or TOOL_ROOT.is_relative_to(candidate):
                raise StorageError("Runtime DATA requires a separate versioned companion")
            return candidate
    raise StorageError("Runtime DATA requires a separate versioned companion: %s is not inside a "
                       "git repository" % path)


def git_dir_of(root):
    """The absolute git directory of the repository holding `root`."""
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    result = subprocess.run(["git", "-C", str(root), "rev-parse", "--absolute-git-dir"],
                            capture_output=True, text=True, timeout=60, env=env)
    if result.returncode != 0 or not result.stdout.strip():
        raise StorageError("The selected companion is not inside a git repository")
    return Path(result.stdout.strip())


def checked_companion_path(path, root):
    """`path` after the companion checks: inside `root`'s own repository, never in Git metadata,
    a nested repository or behind an alias."""
    repository = companion_repository(root)
    path = Path(path).expanduser().absolute()
    _plain_path(path)
    path = path.resolve()
    if not path.is_relative_to(repository):
        raise StorageError("Runtime path escapes the companion")
    if any(part.casefold() == ".git" for part in path.relative_to(repository).parts):
        raise StorageError("Runtime paths cannot enter Git administration")
    for parent in path.parents:
        if parent == repository:
            break
        if os.path.lexists(parent / ".git"):
            raise StorageError("Runtime paths cannot enter a nested repository")
    return path


@contextmanager
def atomic_writer(path, staging, *, binary=False):
    """Stage in `staging` (same volume as `path`), then replace; a failed write keeps the old file."""
    path, staging = Path(path), Path(staging)
    path.parent.mkdir(parents=True, exist_ok=True)
    staging.mkdir(parents=True, exist_ok=True)
    temporary = staging / (uuid.uuid4().hex + ".tmp")
    options = {} if binary else {"encoding": "utf-8", "newline": "\n"}
    try:
        with temporary.open(mode="xb" if binary else "x", **options) as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1:
                raise StorageError("Atomic staging must be a single regular file")
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        if temporary.exists():
            temporary.unlink()


def companion_staging(root):
    """Write staging for companion files: inside the companion's git directory, so it is on the
    same volume, never versioned and never a companion file."""
    return git_dir_of(root) / (SKILL + "-staging")
