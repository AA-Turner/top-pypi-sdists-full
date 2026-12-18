"""Opt-in filing for named inboxes and new downloads. No model calls.

The owner's policy lives outside every managed root. Only the scheduler may file.
Web requests can preview files and configure the managed policy in inbox_setup.
Existing Vault watchers retain their own authority.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import stat
import tempfile
import time
import tomllib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agntspace.infra.source_probe import probe

log = logging.getLogger(__name__)
# arch:deterministic — separate filing authorities, never model-selected.
CHANNELS = ("personal", "archer", "library")
_PARTIALS = (  # arch:deterministic — browser temporary siblings
    ".crdownload",
    ".part",
    ".partial",
    ".download",
    ".tmp",
    ".opdownload",
)
_OFFLINE = 0x441000  # Windows OFFLINE, RECALL_ON_OPEN or RECALL_ON_DATA_ACCESS
_CLOUD = 0x9000001A
_SETTLE = 10
_DOCUMENTS = {  # arch:deterministic — file format safety boundary, rules cannot add executables
    ".pdf",
    ".docx",
    ".pptx",
    ".xlsx",
    ".txt",
    ".md",
    ".epub",
    ".png",
    ".jpg",
    ".jpeg",
    ".csv",
}


@dataclass(frozen=True)
class Rule:
    prefix: str
    suffixes: tuple[str, ...]
    target: Path
    cloud_inbox: str = ""


@dataclass(frozen=True)
class Channel:
    name: str
    root: Path
    inbox: Path
    rules: tuple[Rule, ...]


def _overlap(a: Path, b: Path) -> bool:
    return a.is_relative_to(b) or b.is_relative_to(a)


def _special(p: Path) -> bool:
    return any(
        "vault" in part.casefold()
        or part.casefold()
        in {
            ".agntspace",
            "agntspace",
            "_backup",
            "backup",
            "private",
            "..",
        }
        for part in p.parts
    )


def _safe_info(s: os.stat_result) -> bool:
    flags = getattr(s, "st_file_attributes", 0)
    if flags & 0x400 and getattr(s, "st_reparse_tag", 0) & 0xFFFF0FFF != _CLOUD:
        return False
    return not stat.S_ISLNK(s.st_mode)


def _directory(path: Path, *, app_home: bool = False) -> None:
    if (
        not path.is_absolute()
        or path == path.parent
        or path.anchor.startswith(("\\\\", "//"))
        or _special(path.parent if app_home and path.name == ".agntspace" else path)
    ):
        raise ValueError("unsafe folder")
    for p in (*reversed(path.parents), path):
        s = p.lstat()
        if (
            not _safe_info(s)
            or not stat.S_ISDIR(s.st_mode)
            or getattr(s, "st_file_attributes", 0) & _OFFLINE
        ):
            raise ValueError("folder unavailable or redirected")
    if path.resolve(strict=True) != path:
        raise ValueError("folder alias")


def _child(root: Path, rel: str) -> Path:
    if not isinstance(rel, str) or not rel or ":" in rel or "\\" in rel:
        raise ValueError("expected a relative path with forward slashes")
    if any(
        not part or part.startswith(".") or part.endswith((" ", ".")) for part in rel.split("/")
    ):
        raise ValueError("invalid component")
    p = root / rel
    if not p.is_relative_to(root) or _special(p):
        raise ValueError("outside authorized root")
    return p


def _rule_parts(rule: dict, destination: str) -> tuple[str, tuple[str, ...]]:
    if not isinstance(rule, dict):
        raise ValueError("invalid rule")
    field = "suffixes" if destination == "cloud_inbox" and "suffixes" in rule else "suffix"
    if set(rule) != {"prefix", field, destination}:
        raise ValueError("incomplete rule")
    prefix = rule["prefix"]
    suffixes = rule[field] if field == "suffixes" else [rule[field]]
    if (
        not isinstance(prefix, str)
        or not prefix.strip()
        or any(char in prefix for char in "*/\\?:")
    ):
        raise ValueError("expected a literal filename prefix")
    if not isinstance(suffixes, list) or not suffixes or any(s not in _DOCUMENTS for s in suffixes):
        raise ValueError("unsupported format")
    return prefix.casefold(), tuple(sorted(set(suffixes)))


def _downloads(row: dict, channels: list[Channel], config: Path, vault: Path) -> Channel:
    """Local source only. The only possible targets are already-declared inboxes."""
    if not isinstance(row, dict) or set(row) - {"root", "rules"}:
        raise ValueError("unexpected downloads settings")
    root = Path(row["root"])
    if (
        not root.is_absolute()
        or root == root.parent
        or _special(root)
        or _overlap(root, vault)
        or config.is_relative_to(root)
        or any(_overlap(root, c.root) for c in channels)
    ):
        raise ValueError("downloads must be separate from all managed roots")
    destinations = {c.name: c.inbox for c in channels}
    rules = []
    for rule in row.get("rules", []):
        prefix, suffixes = _rule_parts(rule, "cloud_inbox")
        name = rule["cloud_inbox"]
        if name not in destinations:
            raise ValueError("downloads require a configured cloud inbox")
        rules.append(Rule(prefix, suffixes, destinations[name], name))
    return Channel("downloads", root, root, tuple(rules))


def read_policy(config: Path, vault: Path) -> tuple[bool, list[Channel]]:
    """Reject the entire map if two channels could claim the same destination."""
    if not config.is_absolute() or _special(config) or config.is_relative_to(vault):
        raise ValueError("invalid configuration path")
    _directory(config.parent)
    cs = config.lstat()
    if (
        not _safe_info(cs)
        or not stat.S_ISREG(cs.st_mode)
        or cs.st_size > 65536
        or getattr(cs, "st_file_attributes", 0) & _OFFLINE
    ):
        raise ValueError("invalid configuration file")
    return parse_policy(tomllib.loads(config.read_text(encoding="utf-8-sig")), config, vault)


def parse_policy(raw: dict, config: Path, vault: Path) -> tuple[bool, list[Channel]]:
    """Apply identical channel boundaries to local setup and operator policies."""
    if set(raw) - {"mode", "downloads", *CHANNELS} or raw.get("mode", "preview") not in (
        "preview",
        "automatic",
    ):
        raise ValueError("unknown mode or channel")
    channels = []
    for name in CHANNELS:
        if name not in raw:
            continue
        row = raw[name]
        if not isinstance(row, dict) or set(row) - {"root", "inbox", "rules"}:
            raise ValueError("unexpected channel settings")
        root = Path(row["root"])
        if (
            not root.is_absolute()
            or _special(root)
            or _overlap(root, vault)
            or config.is_relative_to(root)
        ):
            raise ValueError("root must be separate from the Vault and config")
        inbox = _child(root, row.get("inbox", "!Inbox"))
        if name == "personal" and inbox.relative_to(root).parts[0].casefold() == "library":
            raise ValueError("the reference library is a separate channel")
        rules = []
        for rule in row.get("rules", []):
            prefix, suffixes = _rule_parts(rule, "to")
            target = _child(root, rule["to"])
            if name == "personal" and target.relative_to(root).parts[0].casefold() == "library":
                raise ValueError("the reference library is a separate channel")
            if _overlap(target, inbox):
                raise ValueError("destination overlaps intake")
            rules.append(Rule(prefix, suffixes, target))
        channels.append(Channel(name, root, inbox, tuple(rules)))
    if not channels:
        raise ValueError("missing inboxes")
    for a in channels:
        for b in channels:
            if a is b or not _overlap(a.root, b.root):
                continue
            if a.root == b.root or {a.name, b.name} != {"personal", "library"}:
                raise ValueError("shared filing authority")
            if a.name == "personal" and (
                not b.root.is_relative_to(a.root)
                or any(_overlap(p, b.root) for p in [a.inbox, *(r.target for r in a.rules)])
            ):
                raise ValueError("personal rule touches Library")
    if "downloads" in raw:
        channels.append(_downloads(raw["downloads"], channels, config, vault))
    return raw.get("mode") == "automatic", channels


def _fingerprint(value: object) -> str:
    return hashlib.sha256(repr(value).encode("utf-8")).hexdigest()


def _arrival_id(s: os.stat_result) -> str:
    """Keep edits and renames of existing files local. Ignore downloaded mtime."""
    if not s.st_ino:
        raise ValueError("stable file identity required")
    birth = getattr(s, "st_birthtime_ns", s.st_ctime_ns if os.name == "nt" else 0)
    return _fingerprint((s.st_dev, s.st_ino, birth))


def _existing_downloads(
    config: Path, channel: Channel, listing: list[Path], *, initialize: bool, activation: str = ""
) -> set[str] | None:
    """Snapshot pre-existing identities once per source and grant set, never via GET.

    The scheduler and HTTP process share this local sidecar. A fresh grant cannot
    retrospectively upload a file that arrived under a different grant.
    """
    state = config.with_name(config.name + ".downloads.json")
    source_id = _arrival_id(channel.root.lstat())
    grant = _fingerprint((source_id, channel.root, channel.rules))
    if activation:
        grant = _fingerprint((grant, activation))
    try:
        info = state.lstat()
    except FileNotFoundError:
        pass
    else:
        if (
            not _safe_info(info)
            or not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or getattr(info, "st_file_attributes", 0) & _OFFLINE
        ):
            raise ValueError("unsafe downloads history")
        data = json.loads(state.read_text(encoding="utf-8"))
        if (
            not isinstance(data, dict)
            or data.get("schema") != 1
            or not isinstance(data.get("existing"), list)
            or not all(isinstance(item, str) and len(item) == 64 for item in data["existing"])
            or data.get("checksum") != _fingerprint((data.get("grant"), data["existing"]))
        ):
            raise ValueError("invalid downloads history")
        if data.get("grant") == grant:
            return set(data["existing"])
    if not initialize:
        return None
    # Include partials and unsupported files. Renaming one is not a new arrival.
    existing = sorted({_arrival_id(p.lstat()) for p in listing})
    if _arrival_id(channel.root.lstat()) != source_id:
        raise ValueError("downloads changed during setup")
    snapshot = {
        "schema": 1,
        "grant": grant,
        "existing": existing,
        "checksum": _fingerprint((grant, existing)),
    }
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=state.parent, delete=False
        ) as f:
            temporary = Path(f.name)
            json.dump(snapshot, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, state)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return None


def _check_file(
    path: Path, *, downloads: bool = False, existing: set[str] | None = None
) -> tuple[str, os.stat_result | None]:
    s = path.lstat()
    if existing is not None and _arrival_id(s) in existing:
        return "existing", None
    if not _safe_info(s) or not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
        return "unsupported", None
    if getattr(s, "st_file_attributes", 0) & _OFFLINE:
        return "online", None
    if downloads and (
        path.suffix.casefold() in _PARTIALS
        or getattr(s, "st_file_attributes", 0) & 0x100
        or (
            path.suffix.casefold() in _DOCUMENTS
            and any(os.path.lexists(str(path) + ext) for ext in _PARTIALS)
        )
    ):
        return "downloading", None
    if (
        path.name.startswith((".", "~"))
        or path.suffix.casefold() not in _DOCUMENTS
        or _special(path)
        or getattr(s, "st_file_attributes", 0) & 6
    ):
        return "unsupported", None
    if not s.st_size or time.time() - s.st_mtime < _SETTLE:
        return "settling", None
    return "ready", s


def _identity(s: os.stat_result) -> tuple[int, ...]:
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def _matches(channel: Channel, source: Path) -> list[Rule]:
    return [
        r
        for r in channel.rules
        if source.name.casefold().startswith(r.prefix) and source.suffix.casefold() in r.suffixes
    ]


@dataclass(frozen=True)
class FilingObservation:
    """A stable scheduler observation. The path alone cannot identify a folder."""

    channel: str
    source: Path
    target: Path
    identity: tuple[int, ...]
    revision: tuple[str, str, int | None]
    folders: tuple[str, ...]
    policy: str


def _bound_folders(channel: Channel, target: Path, channels: list[Channel]) -> tuple[str, ...]:
    _directory(channel.inbox)
    _directory(target.parent)
    receiver = channel
    if channel.name == "downloads":
        (receiver,) = (c for c in channels if c.name != "downloads" and c.inbox == target.parent)
    return tuple(
        _arrival_id(d.lstat()) for d in (channel.root, channel.inbox, receiver.root, target.parent)
    )


def _observe(
    channel: Channel,
    source: Path,
    target: Path,
    snap: os.stat_result,
    policy: str,
    channels: list[Channel],
) -> FilingObservation:
    if source.parent != channel.inbox or target.name != source.name:
        raise ValueError("unexpected transfer")
    folders = _bound_folders(channel, target, channels)
    if target.parent.lstat().st_dev != snap.st_dev:
        raise ValueError("destination changed")
    # On Windows st_ctime may be creation time. Also bind the no-recall
    # handle's file ID and actual change token without reading document bytes.
    item = probe(source, hash_local=False)
    if (
        item.availability != "local"
        or item.size != snap.st_size
        or item.mtime_ns != snap.st_mtime_ns
    ):
        raise ValueError("source changed")
    revision = (item.item_id, item.version, item.change_ns)
    return FilingObservation(
        channel.name, source, target, _identity(snap), revision, folders, policy
    )


def _file(source: Path, target: Path, snapshot: os.stat_result, *, downloads: bool = False) -> None:
    """No overwrites, no cross-device copy fallback. A collision is a hold."""
    _directory(source.parent)
    _directory(target.parent)
    _, fresh = _check_file(source, downloads=downloads)
    if fresh is None or _identity(fresh) != _identity(snapshot):
        raise OSError("source changed")
    if os.name == "nt":
        # Windows rename fails if the destination exists, including a late arrival.
        source.rename(target)
    else:
        # POSIX rename can clobber a late arrival. Reserve the name exclusively.
        os.link(source, target, follow_symlinks=False)
        if not os.path.samestat(target.lstat(), snapshot) or not os.path.samestat(
            source.lstat(), snapshot
        ):
            raise OSError("source changed")
        source.unlink()


class FileInboxes:
    """Reads a machine-local policy on every pass. Disabled without an explicit path."""

    initialize_downloads = True

    def __init__(
        self, config: Path | None, vault: Path, settings_service: Any, activity_logger: Any = None
    ):
        self._activity = activity_logger
        self._stopping = False
        self.config = config
        self.vault = vault
        self.settings = settings_service
        self._task: asyncio.Task | None = None
        self._previous: dict[Path, FilingObservation] = {}

    def paused(self) -> bool:
        return (
            self._stopping
            or self.settings is None
            or self.settings.get_value("watcher", "paused", False) is not False
        )

    def policy(self) -> tuple[bool, list[Channel], str]:
        assert self.config is not None
        automatic, channels = read_policy(self.config, self.vault)
        return automatic, channels, ""

    def preview(
        self, channel: str = "personal", offset: int = 0, limit: int = 25, view: str = "all"
    ) -> dict:
        # Count every immediate entry but expose at most one bounded page of names.
        return self._scan(False, channel, offset, limit, view)

    def poll(self) -> dict:
        return self._scan(True)

    def _deliver(self, observed: FilingObservation) -> str:
        """Repeat permission and identity checks at the scheduler's write boundary."""
        automatic, channels, activation = self.policy()
        revision = _fingerprint((channels, activation))
        if not automatic or revision != observed.policy or self.paused():
            return "unavailable"
        (channel,) = (c for c in channels if c.name == observed.channel)
        source, target = observed.source, observed.target
        rules = _matches(channel, source)
        if len(rules) != 1 or rules[0].target != target.parent:
            return "unavailable"
        if (
            source.parent != channel.inbox
            or _bound_folders(channel, target, channels) != observed.folders
        ):
            return "unavailable"
        downloads = channel.name == "downloads"
        existing = None
        if downloads:
            if not self.config:
                return "unavailable"
            existing = _existing_downloads(
                self.config, channel, [], initialize=False, activation=activation
            )
            if existing is None:
                return "unavailable"
        state, snap = _check_file(source, downloads=downloads, existing=existing)
        if snap is None:
            return state
        if _observe(channel, source, target, snap, revision, channels) != observed or self.paused():
            return "unavailable"
        if os.path.lexists(target):
            return "collision"
        _file(source, target, snap, downloads=downloads)
        return "filed"

    def _scan(
        self,
        scheduler: bool,
        selected: str = "",
        offset: int = 0,
        limit: int = 0,
        view: str = "all",
        offer=None,
    ) -> dict:
        result: dict[str, Any] = {"mode": "off", "channels": []}
        if not self.config:
            return result
        observed = {}
        try:
            automatic, channels, activation = self.policy()
            if not channels:
                if scheduler:
                    self._previous = {}
                return result
            paused = self.paused()
        except (KeyError, AttributeError, OSError, TypeError, ValueError):
            if scheduler:
                self._previous = {}
            return {"mode": "invalid", "channels": []}
        result["mode"] = "paused" if paused else "automatic" if automatic else "preview"
        revision = _fingerprint((channels, activation)) if automatic else ""
        if selected != "all" and not any(item.name == selected for item in channels):
            selected = channels[0].name
        page: dict[str, Any] = {"entries": [], "offset": offset, "total": 0}
        for channel in channels:
            summary: dict[str, Any] = {
                "name": channel.name,
                "rules": len(channel.rules),
                "available": False,
                "counts": {},
                "entries": [],
                "offset": offset if channel.name == selected else 0,
                "has_more": False,
                "total": 0,
            }
            result["channels"].append(summary)
            downloads = channel.name == "downloads"
            existing = None
            try:
                _directory(channel.inbox)
                contents = list(channel.inbox.iterdir())
                listing = sorted(
                    (
                        p
                        for p in contents
                        if not _special(p)
                        and p.name.casefold() not in ("desktop.ini", "thumbs.db", ".ds_store")
                    ),
                    key=lambda p: p.name.casefold(),
                )
                if downloads and automatic:
                    existing = _existing_downloads(
                        self.config,
                        channel,
                        contents,
                        initialize=self.initialize_downloads and scheduler and not paused,
                        activation=activation,
                    )
                    if existing is None:
                        summary["available"] = True
                        summary["excluded"] = len(listing)
                        continue
            except (OSError, ValueError):
                continue
            summary["available"] = True
            counts: Counter[str] = Counter()
            for source in listing:
                dest = ""
                cloud_inbox = ""
                token = None
                try:
                    state, snap = _check_file(source, downloads=downloads, existing=existing)
                    if state == "existing":
                        summary["excluded"] = summary.get("excluded", 0) + 1
                        continue
                    if snap is not None:
                        matches = _matches(channel, source)
                        if len(matches) != 1:
                            state = "ambiguous" if matches else "unmatched"
                        else:
                            rule = matches[0]
                            folder = rule.target
                            cloud_inbox = rule.cloud_inbox
                            if not downloads:
                                dest = folder.relative_to(channel.root).as_posix()
                            target = folder / source.name
                            _directory(folder)
                            if os.path.lexists(target):
                                state = "collision"
                            elif folder.stat().st_dev != snap.st_dev:
                                state = "unavailable"
                            elif automatic and not scheduler and not paused and offer:
                                state, token = offer(
                                    _observe(channel, source, target, snap, revision, channels)
                                )
                            elif scheduler and automatic and not paused:
                                observed[source] = _observe(
                                    channel, source, target, snap, revision, channels
                                )
                                if self._previous.get(source) != observed[source]:
                                    state = "settling"
                                else:
                                    state = self._deliver(observed[source])
                except FileExistsError:
                    state = "collision"
                except (AttributeError, KeyError, OSError, TypeError, ValueError):
                    state = "unavailable"
                counts[state] += 1
                if (
                    not scheduler
                    and selected in ("all", channel.name)
                    and (
                        view == "all"
                        or (state in ("ready", "confirmation", "approved")) == (view == "matched")
                    )
                ):
                    if offset <= page["total"] < offset + limit:
                        entry = {"name": source.name, "state": state, "destination": dest}
                        if token:
                            entry["token"] = token
                        if cloud_inbox:
                            entry["cloud_inbox"] = cloud_inbox
                        if selected != "all":
                            summary["entries"].append(entry)
                        page["entries"].append({**entry, "channel": channel.name})
                    page["total"] += 1
                summary["total"] += 1
            summary["counts"] = dict(counts)
            summary["has_more"] = channel.name == selected and page["total"] > offset + limit
            if counts["filed"]:
                log.info("File inbox %s filed %d documents", channel.name, counts["filed"])
                if self._activity is not None:
                    try:
                        self._activity.log(
                            category="user",
                            action="file_inbox_document",
                            summary=f"Filed documents in {channel.name} ({counts['filed']})",
                            details={"channel": channel.name, "count": counts["filed"]},
                            importance="medium",
                        )
                    except Exception:
                        log.warning("File inbox activity count could not be recorded.")
        if scheduler:
            self._previous = observed
        else:
            page["has_more"] = page["total"] > offset + limit
            result["page"] = page
        return result

    async def _watch(self) -> None:
        while True:
            try:
                await asyncio.to_thread(self.poll)
            except Exception:
                # Do not put source names, paths, or exception messages into shared logs.
                log.warning("File inbox pass failed. Check local folder access and policy.")
            await asyncio.sleep(30)

    def start(self) -> None:
        if self.config and (not self._task or self._task.done()):
            self._stopping = False
            self._task = asyncio.create_task(self._watch())

    def stop(self) -> None:
        self._stopping = True
        if self._task:
            self._task.cancel()
            self._task = None


class OperatorInboxes(FileInboxes):
    """Keep operator TOML precedence without granting an unjournaled transfer path."""

    def policy(self):
        _, channels, version = super().policy()
        return False, channels, version
