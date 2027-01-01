"""What a server said of itself last time: its codecs and its screens, per saved connection.

A FreeRDP server (the kit's shadow server, release 20261202.20 and newer) tells the client over
its statistics channel what it can encode and which screens it has; the SDL client, which loads
that channel by default (/sdl-astats), writes each list to its log as it comes
(channels/astats/client/astats_main.c):

    server can: AV1 4:2:0 8-bit: libaom (software); HEVC 4:4:4 10-bit: Kvazaar (hardware, off)
    server screens: 1: 1280x720 at 0,0 (primary, shared); 2: 1280x720 at 1280,0

The window keeps the last of each per saved connection in servers.json beside the saved
connections, with the server it came from (host:port) and when it was said. It is a hint and
never a block (the release manager, 2026-12-03): a codec the server could not encode last time
stays choosable, since the server may have changed; a picked screen that was not in its last
list is left out of /server-screens, with a line in the log, and the client itself leaves out
one the server no longer has when it connects ("/server-screens: the server has no screen N").
Another server under the same name (its host or port changed) has no memory until it speaks.

The user's own last pick in the session's top bar (Screens: all, or one) is kept here too, since
a screen's number belongs to that server. The client logs it as

    screen view: picked 2

and gets it back as /sdl-screen:2 at the next Connect. With several displays in full screen a pick
belongs to one display and lasts as long as that full screen ("screen view: display <id> picked
2"): not kept.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

CAN = "abilities"
SCREENS = "screens"
VIEW = "view"
ALL = "all"
# the message part of a WLog line ("[time] [pid:tid] [INFO][tag] - [function]: text"), or a bare one
_LINE = re.compile(r"(?:^|\]: )server (can|screens): (.*?)\s*$")
_KEEP = re.compile(r"(?:^|\]: )codec keep (\d+): (-|Automatic|HEVC|AV1|AV2|H\.264) "
                   r"(-|0|420|444) (-|0|8|10)\s*$")
_VIEW = re.compile(r"(?:^|\]: )screen view: picked (all|[1-9]\d?)\s*$")
_ABILITY = re.compile(r"^(?P<codec>\S+) 4:(?P<chroma>[024]):[024] (?P<bits>\d+)-bit: "
                      r"(?P<backend>.+) \((?P<kind>[^,()]+)(?P<off>, off)?\)$")
_SCREEN = re.compile(r"^(?P<n>\d+): (?P<w>\d+)x(?P<h>\d+) at (?P<x>-?\d+),(?P<y>-?\d+)"
                     r"(?: \((?P<flags>[^()]*)\))?$")
# the server's codec names -> the Display tab's codec rows (codec_list.VIDEO)
CODEC_ROWS = {"AV2": "av2", "AV1": "av1", "HEVC": "hevc", "H.264": "h264"}


@dataclass(frozen=True)
class Ability:
    codec: str      # the server's name: AV1, AV2, HEVC, H.264
    chroma: int     # 420 or 444
    bits: int       # 8, 10
    backend: str    # libaom, Kvazaar, Media Foundation...
    kind: str       # software, hardware, unknown
    off: bool       # built in but turned off on the server


@dataclass(frozen=True)
class Screen:
    number: int     # from 1, as /server-screens names it
    width: int
    height: int
    x: int
    y: int
    primary: bool


def read_line(line: str) -> tuple[str, str] | None:
    """(CAN or SCREENS, the list's text) for a client log line that tells one, else None."""
    m = _LINE.search(line)
    if not m:
        return None
    return (CAN if m.group(1) == "can" else SCREENS), m.group(2)


def read_view(line: str) -> str | None:
    """The screen the user just picked in the session ("all" or its number), else None."""
    m = _VIEW.search(line)
    return m.group(1) if m else None


@dataclass(frozen=True)
class Keep:
    """What the user keeps from a session (codec_list.kept takes the last three)."""
    number: int            # the answer names it
    codec: str | None      # a codec row's id, "" for Automatic, None: not touched
    chroma: int | None     # 420, 444, 0 for Automatic, None: not touched
    bits: int | None       # 8, 10, 0 for Automatic, None: not touched


def read_keep(line: str) -> Keep | None:
    """What the user just kept in the session ("Keep for this computer"), else None."""
    m = _KEEP.search(line)
    if not m:
        return None
    number, codec, chroma, bits = m.groups()
    return Keep(int(number), None if codec == "-" else CODEC_ROWS.get(codec, ""),
                None if chroma == "-" else int(chroma), None if bits == "-" else int(bits))


def parse_abilities(text: str) -> list[Ability]:
    """The entries of a "server can:" list; "no video codec" is an empty list. An entry that
    does not read is left out, the others kept."""
    out = []
    for part in (p.strip() for p in text.split(";")):
        m = _ABILITY.match(part)
        if m:
            # "4:4:4" or "4:2:0": the digit after "4:" tells them apart
            out.append(Ability(m["codec"], 444 if m["chroma"] == "4" else 420, int(m["bits"]),
                               m["backend"], m["kind"], bool(m["off"])))
    return out


def parse_screens(text: str) -> list[Screen]:
    """The screens of a "server screens:" list, by number; "none" is an empty list."""
    out = {}
    for part in (p.strip() for p in text.split(";")):
        m = _SCREEN.match(part)
        if m and int(m["n"]) > 0:
            flags = [f.strip() for f in (m["flags"] or "").split(",")]
            out.setdefault(int(m["n"]), Screen(int(m["n"]), int(m["w"]), int(m["h"]), int(m["x"]),
                                               int(m["y"]), "primary" in flags))
    return [out[n] for n in sorted(out)]


def server_of(v: dict) -> str:
    """The server a connection's memory belongs to: host:port, the port 3389 when empty; through a
    hub the computer's ID."""
    if computer := v.get("hub_id", "").strip():
        return f"hub/{computer}"
    return f"{v.get('host', '').strip().lower()}:{v.get('port', '').strip() or '3389'}"


def codec_hint(row_id: str, i444: bool, abilities: list[Ability]) -> tuple[str, str]:
    """What the server's list says of a Display tab codec row: ("could", "") when it named the
    codec in the row's colour; ("other", "4:2:0") when only in another; ("off", "") when every
    entry of it was off; ("couldn't", "") when not named at all; ("", "") for a row the list never
    names (RemoteFX and its progressive form: every FreeRDP server has them)."""
    names = [c for c, r in CODEC_ROWS.items() if r == row_id]
    if not names:
        return "", ""
    mine = [a for a in abilities if a.codec in names]
    if not mine:
        return "couldn't", ""
    on = [a for a in mine if not a.off]
    if not on:
        return "off", ""
    want = 444 if i444 else 420
    if any(a.chroma == want for a in on):
        return "could", ""
    return "other", "4:4:4" if any(a.chroma == 444 for a in on) else "4:2:0"


def makes_hevc444(abilities: list[Ability]) -> frozenset[int]:
    """The bit depths at which the server makes HEVC 4:4:4; none when it loses by it: where its
    hardware makes 4:2:0, its hardware must make 4:4:4 of the same bit depth too."""
    hevc = [a for a in abilities if a.codec == "HEVC" and not a.off]
    hardware = {(a.chroma, a.bits) for a in hevc if a.kind == "hardware"}
    if not all((444, bits) in hardware for chroma, bits in hardware if chroma == 420):
        return frozenset()
    return frozenset(a.bits for a in hevc if a.chroma == 444)


def pick_numbers(text: str) -> list[int]:
    """The screen numbers a saved pick names, once each, in order ("1,3" -> [1, 3])."""
    out: list[int] = []
    for n in (int(x) for x in re.findall(r"\d+", text)):
        if n > 0 and n not in out:
            out.append(n)
    return out


def screens_value(pick: str, windows: bool, known: list[Screen] | None,
                  windows_ok: bool) -> tuple[str | None, list[int], bool]:
    """What follows /server-screens: for a saved pick, the numbers left out, and whether
    ",windows" was dropped. known: the last list the server told (None: never told, every
    number is sent and the client checks). windows: each screen in a window of its own;
    windows_ok: the client's /help names ",windows" (FreeRDP 20261202.21 and newer). No number
    left means all of the server's screens: "windows" alone, else None (nothing to send)."""
    numbers = pick_numbers(pick)
    dropped: list[int] = []
    if known is not None:
        there = {s.number for s in known}
        dropped = [n for n in numbers if n not in there]
        numbers = [n for n in numbers if n in there]
    parts = [str(n) for n in numbers] + (["windows"] if windows and windows_ok else [])
    return (",".join(parts) or None), dropped, windows and not windows_ok


class Memory:
    """servers.json: {connection name: {"server": host:port, "abilities": text,
    "abilities_at": ISO time, "screens": text, "screens_at": ISO time, "view": "2"}}, in UTF-8."""

    def __init__(self, path: Path):
        self.path = path
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        self.data: dict[str, dict] = data if isinstance(data, dict) else {}

    def entry(self, name: str, v: dict) -> dict:
        """The memory of a connection, {} when there is none or it was of another server."""
        e = self.data.get(name)
        return e if isinstance(e, dict) and e.get("server") == server_of(v) else {}

    def abilities(self, name: str, v: dict) -> tuple[list[Ability], datetime] | None:
        e = self.entry(name, v)
        when = _time(e.get(CAN + "_at"))
        return (parse_abilities(e[CAN]), when) if isinstance(e.get(CAN), str) and when else None

    def screens(self, name: str, v: dict) -> tuple[list[Screen], datetime] | None:
        e = self.entry(name, v)
        when = _time(e.get(SCREENS + "_at"))
        return (parse_screens(e[SCREENS]), when) if isinstance(e.get(SCREENS), str) and when \
            else None

    def remember(self, name: str, v: dict, what: str, text: str, now: datetime) -> bool:
        """Keep a list the server just told; True when the file changed. Another server under
        the name starts a new memory."""
        e = self._own(name, v)
        if e.get(what) == text and _time(e.get(what + "_at")) and \
                _time(e.get(what + "_at")).date() == now.date():
            return False  # the same list the same day: no write for each reconnect
        e[what], e[what + "_at"] = text, now.isoformat(timespec="seconds")
        self.save()
        return True

    def view(self, name: str, v: dict) -> str:
        """The screen picked last in a session of this connection: "all" or its number."""
        e = self.entry(name, v)
        return e[VIEW] if isinstance(e.get(VIEW), str) and \
            re.fullmatch(r"[1-9]\d?", e[VIEW]) else ALL

    def remember_view(self, name: str, v: dict, pick: str) -> bool:
        """Keep the screen the user just picked; True when the file changed."""
        if self.view(name, v) == pick:
            return False
        self._own(name, v)[VIEW] = pick
        self.save()
        return True

    def _own(self, name: str, v: dict) -> dict:
        """The connection's memory to write to, a new one when it was of another server."""
        e = self.data.get(name)
        if not isinstance(e, dict) or e.get("server") != server_of(v):
            e = self.data[name] = {"server": server_of(v)}
        return e

    def rename(self, old: str, new: str):
        if old in self.data and old != new:
            self.data[new] = self.data.pop(old)
            self.save()

    def forget(self, name: str):
        if self.data.pop(name, None) is not None:
            self.save()

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        part = self.path.with_name(self.path.name + ".part")
        part.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
        part.replace(self.path)


def _time(text) -> datetime | None:
    try:
        return datetime.fromisoformat(text) if isinstance(text, str) else None
    except ValueError:
        return None
