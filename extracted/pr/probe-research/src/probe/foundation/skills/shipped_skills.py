"""The skills the CLI's wheel ships (`share/probe-research/skills`, pyproject's shared-data): where they are,
each install profile's list (`profiles.json`), each listed skill's name and description, and where Runs only
copies them in each agent. Stdlib only, but for the harness registry where an agent's folder is asked."""

from __future__ import annotations

import json
import logging
import re
import site
import sys
import sysconfig
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from probe.foundation.skills.skills import split_front_matter

#: The one list of which skills each profile has (`agent/skills/profiles.json`).
PROFILES_FILE = "profiles.json"
#: A skill every shipped folder holds: how a candidate folder is told from an empty one.
PROBE_SKILL = "track-work"
#: A skill's main file.
SKILL_FILE = "SKILL.md"
#: A skill folder name: a slug, so a profile entry can never name a path.
SKILL_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
#: The marker's `source` for a skill the CLI's wheel shipped (Runs only has no plugin to name).
SHIPPED_SOURCE = "probe-research"


@dataclass(frozen=True)
class Skill:
    """One shipped skill, as a prompt lists it."""

    name: str
    description: str


def find_shipped_skills() -> Path | None:
    """The installed skills (the wheel's shared data: under the environment's prefix, or the user base for
    `pip install --user`), else the repo's (a source checkout)."""
    data = [sys.prefix, sysconfig.get_path("data"), site.getuserbase()]
    candidates = [Path(d) / "share" / "probe-research" / "skills" for d in dict.fromkeys(data) if d]
    candidates.append(Path(__file__).resolve().parents[4] / "skills")
    return next((c for c in candidates if (c / PROBE_SKILL / "SKILL.md").is_file()), None)


def load_profile_skills(name: str, root: Path | None = None) -> tuple[str, ...]:
    """`profiles.json`'s list for `name` (`runs`, `full`, `daemon`); () when it names none or is unreadable."""
    folder = root if root is not None else find_shipped_skills()
    if folder is None:
        return ()
    try:
        listed = json.loads((folder / PROFILES_FILE).read_text(encoding="utf-8")).get(name)
    except (OSError, ValueError, AttributeError):
        return ()
    return tuple(slug for slug in listed if isinstance(slug, str)) if isinstance(listed, list) else ()


def get_copies_root(harness, env: "dict[str, str] | None" = None) -> Path | None:
    """Where Runs only copies these skills for `harness` (it has no plugin to carry them): the agent's own
    home's `skills/` (D77), never the shared `~/.agents/skills`. An agent reads it when it has a global
    instructions file or takes the gated copies there (Cursor: no rules file, so its skills alone, B1)."""
    from probe.foundation.harness_registry.harness_registry import CAPABILITY_GATED_SKILLS
    from probe.foundation.skills.gated_skills import get_own_skills_dir

    if harness is None or not ((harness.instructions or {}).get("global") or harness.can(CAPABILITY_GATED_SKILLS)):
        return None
    return get_own_skills_dir(harness, env)


def has_copies(root: Path | None) -> bool:
    """A copy Runs only made from this wheel (`SHIPPED_SOURCE` in its marker; never a gated copy, nor a
    plugin's copy a Full install left) is in `root`: Runs only was set up in that agent. The one mark it
    leaves in an agent with no rules file (Cursor, B1)."""
    if root is None:
        return False
    try:
        return any(_is_shipped_copy(folder) for folder in root.iterdir())
    except OSError:
        return False


def _is_shipped_copy(folder: Path) -> bool:
    from probe.foundation.skills import root_skills_core as core

    if not core.is_ours(folder) or core.is_gated_copy(folder):
        return False
    try:
        mark = json.loads((folder / core.MARKER).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(mark, dict) and mark.get("source") == SHIPPED_SOURCE


def get_description(front_matter: str) -> str:
    """The front matter's top-level `description:`, unquoted, a folded block (`>`/`|`) joined to
    one line; "" without one."""
    lines = front_matter.splitlines()
    for at, line in enumerate(lines):
        key, sep, value = line.partition(":")
        if not sep or key != "description":
            continue
        value = value.strip()
        if value[:1] in (">", "|"):
            block = []
            for follow in lines[at + 1 :]:
                if follow.strip() and not follow[:1].isspace():
                    break
                block.append(follow.strip())
            return " ".join(part for part in block if part)
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        return value
    return ""


def load_skill_file(root: Path, name: str) -> str:
    """`root/<name>/SKILL.md`'s text. Raises OSError/ValueError for a missing or non-UTF-8 file, or
    one that resolves outside `root` (a symlink out); RuntimeError for a symlink loop before 3.13."""
    path = (root / name / SKILL_FILE).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("resolves outside the skills folder")
    return path.read_text(encoding="utf-8")


def _log_skip(name: str, why: str) -> None:
    logging.getLogger(__name__).warning("skill %s left out of the list: %s", name, why)


def list_profile_skills(profile: str, root: Path | None, *, read: Callable[[str], str] | None = None,
                        on_skip: Callable[[str, str], None] = _log_skip) -> tuple[Skill, ...]:
    """`profile`'s skills under `root` with their descriptions, in the profile's order. A skill whose
    SKILL.md cannot be read (`read(name)`; default `load_skill_file`) or has no description is left
    out and passed to `on_skip(name, why)`. Never raises; () without a `root`."""
    if root is None:
        return ()
    found: list[Skill] = []
    for name in load_profile_skills(profile, root):
        try:
            if not SKILL_NAME.fullmatch(name):
                raise ValueError("not a skill folder name")
            text = read(name) if read is not None else load_skill_file(root, name)
            description = get_description(split_front_matter(text)[0])
            if not description:
                raise ValueError("no front-matter description to list it by")
        except (OSError, ValueError, RuntimeError) as exc:  # RuntimeError: a symlink loop, Python < 3.13
            on_skip(name, str(exc))
            continue
        found.append(Skill(name, description))
    return tuple(found)
