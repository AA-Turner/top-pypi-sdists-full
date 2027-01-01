# @scry.entry
# id: code.voice-track-config~8c03e595
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:voice-tools", "voice-tools",
#        "topic:track-config", "track-config", "scope:dashboard", "dashboard"]
# summary: >
#   The Overseer's track_config tool: read only, a track's setup in parts
#   (config, wake_md, archetype, plugins, includes, groups, schedules,
#   state) for one track, several or all. One part of one track comes back
#   whole, cut at 8,000 characters; anything wider is a short summary; all
#   tracks with one config.yaml key counts each value and names the
#   exceptions. Plugins and includes are worked out by the code the wake
#   launcher uses. Secrets are named as set and never returned. Also:
#   track_config, max instances, which model does a track run on,
#   memory_max, mcp_servers, what includes does a track get, is a track
#   paused, track schedules, wake.md by voice.
# rationale: >
#   The Overseer had no way to read a track's configuration and sent every
#   such question to reflect as an ask (originator request, 2026-12-26).
# applies: >
#   adding a part to track_config, changing what a track's configuration
#   is made of, debugging an answer about a track's setup, adding a
#   per-track setting that voice should know
# seeded_questions:
#   - "How does the Overseer read a track's configuration?"
#   - "How many max instances does a track have, asked by voice?"
#   - "track_config voice tool parts"
# @scry.entry.end
"""The Overseer's ``track_config`` tool: what configures a track.

One function, ``for_user``, used by every path that runs the tool: the
webhook route a voice provider calls, the page route and the typed-chat
path. It changes nothing on disk.
"""
from __future__ import annotations

import collections
import difflib
import os
import re
from pathlib import Path

import yaml

from agent.lib import agent_plugins, includes, secret_redact, track_select
from agent.lib.wake_model import track_work_model
from agent.runtime.track_flags import is_human, is_manual

PARTS = ("config", "wake_md", "archetype", "plugins", "includes", "groups",
         "schedules", "state")
READ_LIMIT = 8000      # the Overseer's read limit (voice_read.MAX_CHARS)
SUMMARY_TRACKS = 5     # more tracks than this are counted, not listed
NAMES_SHOWN = 30       # track names given for one value of a count

# What an absent config.yaml setting means.
_UNSET_DEFAULTS = {"max_instances": 1}
_SECRET_KEY = re.compile(
    r"token|secret|passw|api[_-]?key|private[_-]?key|credential|authorization"
    r"|cookie|^env$|^headers$", re.I)
_SECRET_SHAPE = re.compile(
    r"\b(?:sk-[A-Za-z0-9_\-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}"
    r"|xox[abprs]-[A-Za-z0-9\-]{10,}|AKIA[0-9A-Z]{16}"
    r"|pypi-[A-Za-z0-9_\-]{16,}|AIza[0-9A-Za-z_\-]{30,})")

TOOL: dict = {
    "name": "track_config",
    "description": (
        "Returns how a reflect track is set up: its config.yaml settings "
        "(max_instances, model, memory_max, mcp_servers, archetype), "
        "wake.md, archetype, plugins and skills, include files, groups, "
        "schedules and whether it is paused or running. Call it for every "
        "question about a track's setup, such as \"how many max instances "
        "does reflect-worker have\", \"which model does architect run "
        "on\", \"what includes does it get\" or \"which tracks are "
        "paused\"; never ask_reflect for these. With one track and one "
        "part it returns that part whole; otherwise a short summary. To "
        "compare one setting over every track, give track \"all\" and key, "
        "for example key \"max_instances\". Read only: it changes "
        "nothing. Say the facts from text in a sentence or two. Returns "
        "{text}, or {error, tracks} when no track has that name."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "track": {
                "type": "string",
                "description": (
                    "A track's name, such as \"reflect-worker\", several "
                    "names separated by commas, or \"all\"."
                ),
            },
            "parts": {
                "type": "string",
                "description": (
                    "One part, several separated by commas, or \"all\": "
                    + ", ".join(PARTS) + ". Leave it out for a short "
                    "summary of every part."
                ),
            },
            "key": {
                "type": "string",
                "description": (
                    "One config.yaml setting, such as \"max_instances\", "
                    "\"model\" or \"memory_max\". With track \"all\" the "
                    "answer counts each value and names the exceptions."
                ),
            },
        },
        "required": ["track"],
    },
    "runs_on": "server",
}


# ── reading ──────────────────────────────────────────────────────────

def _tracks_dir(root: Path) -> Path:
    return Path(root) / "agent" / "runtime" / "tracks"


def _all_tracks(root: Path) -> list[str]:
    td = _tracks_dir(root)
    if not td.is_dir():
        return []
    return sorted(d.name for d in td.iterdir() if d.is_dir()
                  and not d.is_symlink() and not d.name.startswith("."))


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _config(root: Path, track: str) -> tuple[dict, str]:
    """(config.yaml as a mapping, a note when it could not be read)."""
    path = _tracks_dir(root) / track / "config.yaml"
    if not path.is_file():
        return {}, "no config.yaml"
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}, "config.yaml could not be read"
    if not isinstance(data, dict):
        return {}, "config.yaml is not a mapping"
    return data, ""


def _mask(value, key: str = ""):
    """``value`` with every setting that holds a secret shown as set."""
    if key and _SECRET_KEY.search(key) and not isinstance(
            value, (bool, int, float, type(None))):
        return "(set, not shown)"
    if isinstance(value, dict):
        return {k: _mask(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [_mask(v) for v in value]
    return value


def _flat(value) -> str:
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {_flat(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(_flat(v) for v in value) + "]"
    return str(value)


def _setting(root: Path, track: str, cfg: dict, key: str) -> str:
    """The value ``key`` has for the track, defaults applied."""
    if key == "model":
        return track_work_model(_tracks_dir(root) / track)
    if key in cfg:
        return _flat(_mask(cfg[key], key))
    if key in _UNSET_DEFAULTS:
        return str(_UNSET_DEFAULTS[key])
    return "not set"


def _live_wakes(track_dir: Path) -> int:
    """Wakes running now, from the wake.lock files. Removes nothing."""
    locks = [track_dir / "wake.lock"]
    locks += sorted(track_dir.glob(".instances/*/wake.lock"))
    live = 0
    for lock in locks:
        try:
            pid = int(_read(lock).split()[0])
            os.kill(pid, 0)
        except PermissionError:
            pass
        except (ValueError, IndexError, OSError):
            continue
        live += 1
    return live


def _mode(track_dir: Path) -> str:
    if is_human(track_dir):
        return "never wakes (human.flag)"
    if is_manual(track_dir):
        return "paused (manual.flag)"
    return "on"


def _schedules(root: Path, track: str) -> list[dict]:
    from agent.cli.ops.schedule import list_schedules  # noqa: PLC0415
    return list_schedules(track=track, tracks_dir=_tracks_dir(root))["schedules"]


def _what_it_is(wake: str) -> str:
    """The first sentence of "What this track IS", else of the first
    paragraph after the headings."""
    text = re.sub(r"<!--.*?-->", "", wake, flags=re.S)
    m = re.search(r"^##\s+What this track IS\s*$(.*?)(?=^##\s|\Z)", text,
                  re.M | re.S | re.I)
    body = m.group(1) if m else text
    for para in re.split(r"\n\s*\n", body):
        para = " ".join(para.split())
        if not para or para.startswith("#"):
            continue
        sentence = re.split(r"(?<=[.!?])\s", para, maxsplit=1)[0]
        return sentence[:300]
    return ""


def _plugins(root: Path, track: str) -> list[dict]:
    """The plugins that grant the track a skill, by the launcher's code."""
    sel = agent_plugins.select(track, root, make_trees=False)
    return [r for r in sel.record if r["skills"] or r["status"] == "invalid"]


def _includes(root: Path, track: str) -> list[tuple[str, str]]:
    """(file name, why) of every include a wake of the track gets."""
    out = []
    for inc in includes.read_all(root):
        ok, why = inc.applies(track)
        if ok:
            out.append((inc.name, why))
    return out


def _archetype(root: Path, cfg: dict) -> tuple[str, list[str]]:
    name = cfg.get("archetype")
    if not isinstance(name, str) or not name.strip():
        return "", []
    name = name.strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
        return name, []
    rel = f"agent/archetypes/{name}.md"
    files = [rel] if (Path(root) / rel).is_file() else []
    files += sorted(
        f"agent/projects/{p.parents[2].name}/{rel}"
        for p in Path(root).glob(f"agent/projects/*/{rel}"))
    return name, files


def _groups_text(root: Path) -> str:
    folder = Path(root) / "agent" / "groups"
    names = sorted(p.stem for p in folder.glob("*.y*ml")) if folder.is_dir() else []
    if not names:
        return ("No groups: agent/groups does not exist yet, so a group: "
                "pattern in an include or a plugin matches no track.")
    return (f"Group files: {', '.join(names)}. The wake launcher does not "
            "apply groups yet, so a group: pattern matches no track.")


# ── one track ────────────────────────────────────────────────────────

def summary(root: Path, track: str, part: str) -> str:
    """One or two lines about one part of one track."""
    tdir = _tracks_dir(root) / track
    cfg, note = _config(root, track)
    if part == "config":
        bits = [f"max_instances {_setting(root, track, cfg, 'max_instances')}",
                "model " + _setting(root, track, cfg, "model")
                + ("" if cfg.get("model") else " (box default)"),
                f"memory_max {_setting(root, track, cfg, 'memory_max')}",
                _mode(tdir)]
        others = [k for k in cfg
                  if k not in ("max_instances", "model", "memory_max")]
        line = ", ".join(bits)
        if others:
            line += "; also sets " + ", ".join(others)
        return line + (f" ({note})" if note else "")
    if part == "wake_md":
        wake = _read(tdir / "wake.md")
        return (_what_it_is(wake) or "has no description") if wake else "no wake.md"
    if part == "archetype":
        name, files = _archetype(root, cfg)
        if not name:
            return "none"
        return f"{name}; files: {', '.join(files) or 'none found'}"
    if part == "plugins":
        rows = _plugins(root, track)
        return "; ".join(
            f"{r['name']}: {', '.join(s.split(':', 1)[-1] for s in r['skills'])}"
            if r["skills"] else f"{r['name']}: invalid file"
            for r in rows) or "none"
    if part == "includes":
        names = [n for n, _why in _includes(root, track)]
        return f"{len(names)}: {', '.join(names)}" if names else "none"
    if part == "groups":
        return _groups_text(root)
    if part == "schedules":
        rows = _schedules(root, track)
        on = [str(r["id"]) for r in rows if r["enabled"]]
        if not rows:
            return "none"
        return (f"{len(on)} enabled of {len(rows)}"
                + (f": {', '.join(on)}" if on else ""))
    if part == "state":
        live = _live_wakes(tdir)
        status = {}
        try:
            status = yaml.safe_load(_read(tdir / "status.yaml")) or {}
        except yaml.YAMLError:
            pass
        said = status.get("state") if isinstance(status, dict) else None
        line = f"{_mode(tdir)}; {live} wake{'' if live == 1 else 's'} running now"
        return line + (f"; status.yaml says {said}" if said else "")
    raise ValueError(part)


def whole(root: Path, track: str, part: str) -> str:
    """One part of one track in full."""
    tdir = _tracks_dir(root) / track
    cfg, note = _config(root, track)
    if part == "config":
        lines = [f"{track} config.yaml settings (comments left out):"]
        if cfg:
            lines.append(yaml.safe_dump(_mask(cfg), sort_keys=False,
                                        allow_unicode=True).rstrip())
        lines.append(note or "")
        for key in ("max_instances", "model"):
            if key not in cfg:
                lines.append(f"{key} is not set, so it is "
                             f"{_setting(root, track, cfg, key)}.")
        return "\n".join(x for x in lines if x)
    if part == "wake_md":
        return _read(tdir / "wake.md") or f"{track} has no wake.md."
    if part == "archetype":
        name, files = _archetype(root, cfg)
        if not name:
            return f"{track} declares no archetype."
        lines = [f"{track} declares archetype {name}. A wake gets the copy "
                 "from each project its messages name.",
                 "Files: " + (", ".join(files) or "none found")]
        if files:
            lines += [f"--- {files[0]} ---", _read(Path(root) / files[0])]
        return "\n".join(lines)
    if part == "plugins":
        rows = _plugins(root, track)
        if not rows:
            return f"No plugin grants {track} anything."
        lines = []
        for r in rows:
            if r["status"] == "invalid":
                lines.append(f"{r['file']}: invalid: {r['problem']}")
                continue
            why = "; ".join(g["reason"] for g in r["grants"] if g["selected"])
            lines.append(f"{r['file']}: version {r['version']}, commit "
                         f"{str(r['ref'])[:7]}; skills "
                         f"{', '.join(r['skills'])} (by {why})")
        return "\n".join(lines)
    if part == "includes":
        rows = _includes(root, track)
        if not rows:
            return f"No include reaches {track}."
        return "\n".join(
            [f"{len(rows)} include files go into a wake of {track}:"]
            + [f"agent/includes/{n} (by {why})" for n, why in rows])
    if part == "schedules":
        rows = _schedules(root, track)
        if not rows:
            return f"{track} has no schedules."
        lines = []
        for r in rows:
            when = f"cron {r['cron']}" if r["cron"] else f"interval {r['interval']}"
            state = "enabled" if r["enabled"] else "off"
            if not r["valid"]:
                state = f"refused by the scheduler: {r['invalid_reason']}"
            lines.append(
                f"{r['id']}: {when}, {state}, to {r['recipient']}, next "
                f"{r['next_fire'] or 'never'}. {r['description']}")
        return "\n".join(lines)
    return summary(root, track, part)


# ── many tracks ──────────────────────────────────────────────────────

def _named(names: list[str]) -> str:
    more = len(names) - NAMES_SHOWN
    return ", ".join(names[:NAMES_SHOWN]) + (f" and {more} more" if more > 0 else "")


def count_key(root: Path, tracks: list[str], key: str) -> str:
    """Each value ``key`` has over ``tracks``, the common one as a count
    and every other one with its tracks."""
    by_value: dict[str, list[str]] = collections.defaultdict(list)
    unset = 0
    for t in tracks:
        cfg, _note = _config(root, t)
        by_value[_setting(root, t, cfg, key)].append(t)
        unset += key not in cfg
    if not by_value:
        return "There are no tracks."
    ranked = sorted(by_value.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    top, rest = ranked[0], ranked[1:]
    text = f"{len(top[1])} of {len(tracks)} tracks have {key} {top[0]}."
    if rest:
        text += " Others: " + "; ".join(
            f"{value}: {_named(names)}" for value, names in rest) + "."
    if unset and key in _UNSET_DEFAULTS:
        text += f" {unset} do not set it, which means {_UNSET_DEFAULTS[key]}."
    elif unset and key == "model":
        text += f" {unset} do not set it and run on the box default."
    return text


def _per_file(rows: dict[str, list[str]], total: int) -> str:
    lines = []
    for name, got in sorted(rows.items()):
        if len(got) == total:
            lines.append(f"{name}: all {total}")
        elif len(got) <= SUMMARY_TRACKS:
            lines.append(f"{name}: {', '.join(got)}")
        else:
            lines.append(f"{name}: {len(got)} tracks")
    return "; ".join(lines) or "none"


def count_part(root: Path, tracks: list[str], part: str) -> str:
    """One part over many tracks."""
    total = len(tracks)
    if part == "config":
        return "\n".join(count_key(root, tracks, k)
                         for k in ("max_instances", "model", "memory_max"))
    if part == "state":
        modes: dict[str, list[str]] = collections.defaultdict(list)
        running = []
        for t in tracks:
            tdir = _tracks_dir(root) / t
            modes[_mode(tdir)].append(t)
            live = _live_wakes(tdir)
            if live:
                running.append(f"{t} ({live})")
        # The paused ones are asked about by name; the other modes are
        # named only when the list is short enough to say.
        counted = "; ".join(
            f"{mode}: {len(names)}"
            + (f" ({_named(names)})"
               if mode.startswith("paused") or len(names) <= SUMMARY_TRACKS
               else "")
            for mode, names in sorted(modes.items()))
        return f"{counted}. Running now: {', '.join(running) or 'none'}."
    if part in ("includes", "plugins"):
        rows: dict[str, list[str]] = collections.defaultdict(list)
        if part == "includes":
            read = includes.read_all(root)
            for inc in read:
                rows[inc.name] = [t for t in tracks if inc.applies(t)[0]]
        else:
            files, _bad = agent_plugins.load_all(root)
            for pf in files:
                for t in tracks:
                    for g in pf.grants:
                        if track_select.selects(t, g.include, g.exclude)[0]:
                            rows[pf.name].append(t)
                            break
        return f"Over {total} tracks: {_per_file(rows, total)}."
    if part == "groups":
        return _groups_text(root)
    if part == "wake_md":
        have = sum((_tracks_dir(root) / t / "wake.md").is_file() for t in tracks)
        return (f"{have} of {total} tracks have a wake.md. Name one track to "
                "hear what it is.")
    if part == "archetype":
        got = []
        for t in tracks:
            name, _files = _archetype(root, _config(root, t)[0])
            if name:
                got.append(f"{t}: {name}")
        return "Archetypes: " + ("; ".join(got) or "none") + "."
    if part == "schedules":
        counts = []
        for t in tracks:
            on = sum(1 for r in _schedules(root, t) if r["enabled"])
            if on:
                counts.append(f"{t} ({on})")
        return (f"{len(counts)} of {total} tracks have an enabled schedule: "
                f"{', '.join(counts) or 'none'}.")
    raise ValueError(part)


# ── the tool ─────────────────────────────────────────────────────────

def _list(value) -> list[str]:
    if isinstance(value, (list, tuple)):
        items = [str(v) for v in value]
    else:
        items = re.split(r"[,;]|\band\b(?=\s)", str(value or ""))
    return [i.strip() for i in items if i and i.strip()]


def _resolve(root: Path, wanted: list[str]) -> tuple[list[str], list[str]]:
    """(track names found, words that name no track). Spoken forms such
    as "reflect worker" and old names of renamed tracks are accepted."""
    names = _all_tracks(root)
    td = _tracks_dir(root)
    found, missing = [], []
    for word in wanted:
        norm = re.sub(r"[\s_]+", "-", word.strip().lower())
        hit = next((n for n in names if n.lower() in (norm, word.lower())), "")
        link = td / norm
        if not hit and re.fullmatch(r"[a-z0-9._-]+", norm) and link.is_symlink():
            real = link.resolve().name
            hit = real if real in names else ""
        if hit:
            if hit not in found:
                found.append(hit)
        else:
            missing.append(word)
    return found, missing


def _parts(value) -> tuple[list[str], list[str]]:
    out, unknown = [], []
    for word in _list(value):
        norm = re.sub(r"[\s.-]+", "_", word.lower())
        norm = {"wake": "wake_md", "schedule": "schedules", "plugin": "plugins",
                "include": "includes", "group": "groups",
                "configuration": "config", "config_yaml": "config"}.get(norm, norm)
        if norm == "all":
            return list(PARTS), []
        if norm in PARTS:
            out.append(norm)
        else:
            unknown.append(word)
    return list(dict.fromkeys(out)), unknown


def answer(root: Path, track="", parts="", key="") -> dict:
    """What ``track_config`` returns. See TOOL for the arguments."""
    every = _all_tracks(root)
    wanted = _list(track)
    key = str(key or "").strip().strip(".").replace(" ", "_").lower()
    chosen, unknown = _parts(parts)
    if unknown:
        return {"error": f"No part is called {', '.join(unknown)}. The parts "
                         f"are {', '.join(PARTS)}."}
    if not wanted:
        return {"error": "Give a track's name, or all.", "tracks": every[:60]}
    if any(w.lower() in ("all", "every", "all tracks", "*") for w in wanted):
        names = every
    else:
        names, missing = _resolve(root, wanted)
        if missing:
            close = difflib.get_close_matches(
                re.sub(r"\s+", "-", missing[0].lower()), every, n=8, cutoff=0.4)
            return {"error": f"No track is called {', '.join(missing)}.",
                    "tracks": close or every[:60]}
    many = len(names) > SUMMARY_TRACKS
    if key:
        if many:
            text = count_key(root, names, key)
        else:
            text = "\n".join(
                f"{t}: {key} {_setting(root, t, _config(root, t)[0], key)}"
                for t in names)
        return {"text": text}
    if many:
        shown = chosen or ["config", "state"]
        return {"text": "\n".join(
            f"{p}: {count_part(root, names, p)}" for p in shown)}
    if len(names) == 1 and len(chosen) == 1 and len(_list(parts)) == 1 \
            and _list(parts)[0].lower() != "all":
        return {"text": whole(root, names[0], chosen[0])}
    blocks = []
    for t in names:
        lines = [f"{p}: {summary(root, t, p)}" for p in (chosen or PARTS)]
        blocks.append("\n".join([f"{t}:"] + lines))
    return {"text": "\n\n".join(blocks)}


def _scrub(root: Path, text: str) -> str:
    """No secret value leaves: every known one and every token shape."""
    secrets = os.environ.get(secret_redact.ENV_DIR, "").strip()
    folder = Path(secrets) if secrets else Path(root) / "agent" / "secrets"
    text, _names = secret_redact.redact(text, folder)
    return _SECRET_SHAPE.sub("(secret, not shown)", text)


def _cut(text: str) -> str:
    if len(text) <= READ_LIMIT:
        return text
    note = (f"\n[Cut here: the first {READ_LIMIT - 200:,} of {len(text):,} "
            "characters are shown.]")
    return text[:READ_LIMIT - 200] + note


def for_user(root: Path, user: str, track="", parts="", key="") -> dict:
    """``answer`` read from the project at ``root``, secrets removed and
    cut at the read limit. Never raises: a read that fails gives {error}.
    ``user`` is unused today and kept so every voice tool takes the same
    first arguments."""
    try:
        out = answer(Path(root), track, parts, key)
        for field in ("text", "error"):
            if field in out:
                out[field] = _cut(_scrub(root, out[field]))
        return out
    except Exception as exc:  # noqa: BLE001 - a tool answers, never raises
        return {"error": f"The track's setup could not be read: "
                         f"{type(exc).__name__}."}
