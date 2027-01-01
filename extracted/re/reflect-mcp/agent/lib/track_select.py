# <!-- @scry.entry
# id: code.track-select~3c099a77
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:track-select"
#   - "track-select"
#   - "topic:includes"
#   - "includes"
#   - "topic:plugins"
#   - "plugins"
#   - "topic:groups"
#   - "groups"
#   - "scope:substrate"
#   - "substrate"
# summary: >
#   The one matcher that decides whether a track is selected by a list of
#   include and exclude patterns. selects(track, include, exclude, groups)
#   returns (selected, reason). A name pattern is an fnmatchcase glob on
#   the track name; a pattern starting with "group:" matches a track that
#   is a member of that group (groups=None: never matches, and the reason
#   says groups are not built). Exclude wins over include. A reserved
#   name ("@control", a session kind, never a track) is selected only
#   by a pattern that is exactly that name: no wildcard and no group
#   reaches it. Used by
#   _read_includes in agent/runtime/prompt.py (agent/includes frontmatter)
#   and, from unit U2 of the agent plugins design, by the plugin loader,
#   so one pattern selects the same tracks in both. Also: track_select,
#   selects, include exclude patterns, fnmatch track name, group pattern,
#   group: prefix, track matcher, includes matching, plugin grants
#   matching, reason string, agent plugins U1, reserved name, @control,
#   control session includes.
# rationale: >
#   Includes and plugin grants use the same pattern syntax. With two
#   copies of the matching code the same pattern could select different
#   tracks; one function keeps them the same (design.agent-plugins~9d22c61e
#   section 1, unit U1).
# applies: >
#   matching a track against include or exclude patterns, adding a new
#   per-track selection (includes, plugins, skills), explaining why a track
#   got an include or plugin, wiring groups into track selection
# seeded_questions:
#   - "How is a track matched against include patterns?"
#   - "Where is the include/exclude matcher for tracks?"
#   - "track_select selects group: pattern"
#   - "Why did a track get or not get an include?"
#   - "Does include * match @control?"
# implements:
#   - "design.agent-plugins~9d22c61e"
# @scry.entry.end -->
"""Select a track by include and exclude patterns.

Two kinds of pattern:

- A name glob, matched with ``fnmatch.fnmatchcase`` against the track
  name: ``"*"``, ``"stagebase-*"``, ``"architect"``.
- A group reference, ``group:<name>``. It matches when ``groups`` maps
  ``<name>`` to a set that contains the track. Groups are not built yet,
  so callers pass ``groups=None`` and a group pattern then never matches.

A track is selected when any include pattern matches and no exclude
pattern matches; exclude wins.

A name that starts with ``@`` is never a track: it is reserved for
session kinds and other targets that are not tracks (``@control``, the
control session). Such a name matches only a pattern that is exactly
that name, in ``include`` and in ``exclude`` alike.
"""
from __future__ import annotations

import fnmatch
from collections.abc import Iterable, Mapping

GROUP_PREFIX = "group:"
RESERVED_PREFIX = "@"


def _match(
    track: str,
    pattern: str,
    groups: Mapping[str, Iterable[str]] | None,
) -> tuple[bool, str | None]:
    """Return (matched, note). note is set when a group pattern was skipped."""
    if track.startswith(RESERVED_PREFIX):
        return pattern == track, None
    if pattern.startswith(GROUP_PREFIX):
        name = pattern[len(GROUP_PREFIX):]
        if groups is None:
            return False, f'group pattern "{pattern}" skipped: groups are not built'
        members = groups.get(name)
        if members is None:
            return False, f'group pattern "{pattern}" skipped: no group "{name}"'
        return track in members, None
    return fnmatch.fnmatchcase(track, pattern), None


def selects(
    track: str,
    include: Iterable[str],
    exclude: Iterable[str] = (),
    groups: Mapping[str, Iterable[str]] | None = None,
) -> tuple[bool, str]:
    """Return (selected, reason) for ``track`` under the given patterns.

    The reason names the exclude pattern that removed the track, the
    include pattern that selected it, or says that no include pattern
    matched. Group patterns skipped because groups are not built (or the
    group does not exist) are added to the reason.
    """
    notes: list[str] = []

    for pattern in exclude:
        pattern = str(pattern)
        hit, note = _match(track, pattern, groups)
        if note:
            notes.append(note)
        if hit:
            return False, _with_notes(f'exclude "{pattern}"', notes)

    for pattern in include:
        pattern = str(pattern)
        hit, note = _match(track, pattern, groups)
        if note:
            notes.append(note)
        if hit:
            return True, _with_notes(f'include "{pattern}"', notes)

    return False, _with_notes("no include pattern matched", notes)


def _with_notes(reason: str, notes: list[str]) -> str:
    if not notes:
        return reason
    return reason + "; " + "; ".join(notes)
