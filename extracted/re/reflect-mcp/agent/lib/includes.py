# @scry.entry
# id: code.include-reader~dd3c489d
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:includes", "includes", "topic:wake-prompt", "wake-prompt",
#        "topic:tracks", "tracks", "scope:runtime", "runtime"]
# summary: >
#   The one reader of agent/includes/: which files are there, each one's
#   include and exclude patterns, text or the reason it is skipped, and
#   which of them a track gets. The wake prompt (_read_includes) and the
#   Overseer's track_config tool both use it, so they cannot disagree.
#   It is the reader half of unit U18 of design.tracks-unified-view.
#   Also: include reader, agent/lib/includes.py, read_all, matching,
#   includes_dir, which includes apply to a track, include frontmatter.
# rationale: >
#   A second copy of the folder path, the frontmatter parsing or the
#   matching would let a tool say a track gets a file its wake does not.
# applies: >
#   changing how an include is parsed or matched, showing which includes
#   reach a track, building the Includes tab of the Tracks view
# seeded_questions:
#   - "Which includes does a track's wake get?"
#   - "Where is agent/includes read?"
#   - "include reader shared with the wake prompt"
# implements:
#   - "design.tracks-unified-view~9c2567fa"
# @scry.entry.end
"""Read agent/includes/*.md and say which files a track gets."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from agent.lib import track_select


@dataclass(frozen=True)
class Include:
    name: str                       # file name, such as scry-sql.md
    include: tuple = ()
    exclude: tuple = ()
    body: str = ""                  # text after the frontmatter
    skipped: str = ""               # why no wake gets it; "" when readable

    def applies(self, track: str) -> tuple[bool, str]:
        """(does a wake of ``track`` get this file, why)."""
        if self.skipped:
            return False, self.skipped
        # Groups are not built: a group: pattern never matches.
        return track_select.selects(track, self.include, self.exclude,
                                    groups=None)


def includes_dir(root: Path) -> Path:
    """The only place the include folder is named."""
    return Path(root) / "agent" / "includes"


def _parse(name: str, raw: str) -> Include:
    def bad(reason: str) -> Include:
        return Include(name, skipped=reason)

    if not raw.startswith("---\n"):
        return bad("missing YAML frontmatter")
    rest = raw[4:]
    end = rest.find("\n---")
    if end < 0:
        return bad("unterminated frontmatter")
    body_start = end + len("\n---")
    if body_start < len(rest) and rest[body_start] == "\n":
        body_start += 1
    try:
        fm = yaml.safe_load(rest[:end]) or {}
    except yaml.YAMLError as exc:
        return bad(f"invalid YAML frontmatter ({exc})")
    if not isinstance(fm, dict):
        return bad("frontmatter not a mapping")
    include = fm.get("include")
    if not isinstance(include, list):
        return bad("`include` field missing or not a list")
    exclude = fm.get("exclude", [])
    if not isinstance(exclude, list):
        return bad("`exclude` field present but not a list")
    return Include(name, tuple(str(p) for p in include),
                   tuple(str(p) for p in exclude), rest[body_start:])


def read_all(root: Path) -> list[Include]:
    """Every .md file of the include folder, in name order."""
    folder = includes_dir(root)
    if not folder.is_dir():
        return []
    out: list[Include] = []
    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.suffix != ".md":
            continue
        try:
            raw = path.read_text()
        except OSError as exc:
            out.append(Include(path.name, skipped=f"read failed ({exc})"))
            continue
        out.append(_parse(path.name, raw))
    return out
