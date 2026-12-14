"""Primary-device setup for file inboxes. Browser input never chooses a source path."""

from __future__ import annotations

import json
import logging
import os
import secrets
import stat
import tempfile
import time
from pathlib import Path
from typing import Any

from filelock import FileLock

from agntspace.automation.file_inboxes import (
    _DOCUMENTS,
    _OFFLINE,
    CHANNELS,
    Channel,
    FileInboxes,
    _directory,
    _fingerprint,
    _overlap,
    _safe_info,
    parse_policy,
)

log = logging.getLogger(__name__)


class StalePolicy(Exception):
    """The owner must first review the current policy on this node."""


def local_sources() -> dict[str, Path]:
    """OneDrive can point to the business account. Never infer Personal from it."""
    home = Path.home()
    personal = Path(os.environ.get("OneDriveConsumer") or home / "OneDrive")  # noqa: SIM112
    roots = {"personal": personal, "library": personal / "Library", "downloads": home / "Downloads"}
    business = os.environ.get("OneDriveCommercial")  # noqa: SIM112
    if business:
        roots["archer"] = Path(business)
    return roots


def _write(path: Path, data: dict) -> None:
    encoded = json.dumps(data, ensure_ascii=False).encode("utf-8")
    if len(encoded) > 65536:
        raise ValueError("policy too large")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
            handle.close()
            os.replace(temp, path)
        finally:
            handle.close()
            temp.unlink(missing_ok=True)


def _read(path: Path) -> dict:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return {}
    if (
        not _safe_info(info)
        or not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or info.st_size > 65536
        or getattr(info, "st_file_attributes", 0) & _OFFLINE
    ):
        raise ValueError("unsafe policy")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not data:
        raise ValueError("invalid policy")
    return data


def _available(path: Path) -> bool:
    try:
        _directory(path)
        return True
    except (OSError, ValueError):
        return False


class ManagedInboxes(FileInboxes):
    """Share a machine policy between web and scheduler, outside the Vault."""

    def __init__(self, home: Path, vault: Path, settings_service: Any, activity_logger: Any = None):
        self.path = home / "file-inboxes.json"
        self.status_path = home / "file-inboxes.last.json"
        self.lock = FileLock(str(self.path) + ".lock", timeout=5)
        self._active = ""
        super().__init__(self.path, vault, settings_service, activity_logger)

    def _roots(self) -> dict[str, Path]:
        home = self.path.parent
        _directory(home, app_home=True)
        roots = local_sources()
        if (
            home.is_relative_to(self.vault)
            or any(home.is_relative_to(p) for p in roots.values())
            or any(part.casefold().startswith("onedrive") for part in home.parts)
        ):
            raise ValueError("setup needs a local home")
        return {k: p for k, p in roots.items() if p.is_absolute() and not _overlap(p, self.vault)}

    def _validate(self, data: dict, roots: dict[str, Path]) -> tuple[bool, list[Channel], str]:
        if not data:
            return False, [], ""
        policy = data["policy"]
        version = data["version"]
        if not isinstance(policy, dict) or not isinstance(version, str) or not version:
            raise ValueError("invalid setup")
        automatic, channels = parse_policy(policy, self.path, self.vault)
        for channel in channels:
            if channel.root != roots.get(channel.name):
                raise ValueError("account changed")
            if channel.name == "downloads":
                destinations = set()
                for rule in channel.rules:
                    if (
                        rule.prefix != f"send-{rule.cloud_inbox}-"
                        or rule.cloud_inbox in destinations
                    ):
                        raise ValueError("unsupported download prefix")
                    destinations.add(rule.cloud_inbox)
            elif channel.inbox != channel.root / "!Inbox":
                raise ValueError("invalid inbox")
        return automatic, channels, version

    def policy(self) -> tuple[bool, list[Channel], str]:
        if not os.path.lexists(self.path):
            return False, [], ""
        roots = self._roots()
        return self._validate(_read(self.path), roots)

    def setup(self) -> dict:
        roots = self._roots()
        data = _read(self.path)
        try:
            automatic, channels, _ = self._validate(data, roots)
            mode = ("automatic" if automatic else "preview") if data else "off"
        except (ValueError, KeyError, TypeError, AttributeError):
            mode, channels = "invalid", []
        folders = {}
        configured = {}
        for name in (*CHANNELS, "downloads"):
            if name not in roots:
                continue
            root = roots[name]
            inbox = root if name == "downloads" else root / "!Inbox"
            folders[name] = {"path": str(inbox), "available": _available(inbox)}
        for channel in channels:
            if channel.name == "downloads":
                configured[channel.name] = [
                    {
                        "cloud_inbox": r.cloud_inbox,
                        "prefix": r.prefix.upper(),
                        "suffixes": list(r.suffixes),
                    }
                    for r in channel.rules
                ]
            else:
                configured[channel.name] = data["policy"][channel.name]["rules"]
        return {
            "version": _fingerprint((data, sorted(roots.items()))),
            "mode": mode,
            "folders": folders,
            "rules": configured,
            "formats": sorted(_DOCUMENTS),
        }

    def save(self, body: dict) -> dict:
        """Save always returns to preview. Activation accepts a saved version only."""
        roots = self._roots()
        with self.lock:
            current = self.setup()
            if body.get("version") != current["version"]:
                raise StalePolicy
            action = body.get("action")
            if action == "save" and set(body) == {"version", "action", "rules"}:
                rules = body["rules"]
                if not isinstance(rules, dict) or not rules or set(rules) - roots.keys():
                    raise ValueError("invalid sources")
                raw: dict[str, Any] = {"mode": "preview"}
                for name, items in rules.items():
                    if not isinstance(items, list) or len(items) > 100:
                        raise ValueError("invalid rule list")
                    raw[name] = {"root": str(roots[name]), "rules": items}
            elif action in {"enable", "pause", "disconnect"} and set(body) == {"version", "action"}:
                if action == "disconnect":
                    self.path.unlink(missing_ok=True)
                    self.status_path.unlink(missing_ok=True)
                    self.path.with_name(self.path.name + ".downloads.json").unlink(missing_ok=True)
                    self._record(action)
                    return self.setup()
                if current["mode"] != ("preview" if action == "enable" else "automatic"):
                    raise StalePolicy
                raw = _read(self.path)["policy"]
                raw["mode"] = "automatic" if action == "enable" else "preview"
            else:
                raise ValueError("invalid action")
            updated = {"version": secrets.token_hex(16), "policy": raw}
            _, channels, _ = self._validate(updated, roots)
            if action != "pause":
                for source in channels:
                    _directory(source.inbox)
                    for rule in source.rules:
                        _directory(rule.target)
                        if rule.target.stat().st_dev != source.inbox.stat().st_dev:
                            raise ValueError("cross-volume rule")
                        if any(ord(c) < 32 for c in rule.prefix):
                            raise ValueError("invalid prefix")
                if action == "enable" and not any(c.rules for c in channels):
                    raise ValueError("no automatic routes")
            _write(self.path, updated)
            self._record(action)
            return self.setup()

    def _record(self, action: str) -> None:
        if self._activity:
            try:
                self._activity.log(
                    category="user",
                    action="file_inbox_policy",
                    summary=f"File inbox policy: {action}",
                    details={"change": action},
                    importance="high",
                )
            except Exception:
                log.warning("File inbox settings activity could not be recorded.")

    def preview(self, channel="personal", offset=0, limit=25, view="all") -> dict:
        result = super().preview(channel, offset, limit, view)
        result["managed"] = True
        if result["mode"] == "automatic":
            try:
                _, _, version = self.policy()
                status = _read(self.status_path)
                if status.get("version") == version:
                    result["last_poll"] = status["at"]
                    result["last_filed"] = status["filed"]
            except (OSError, KeyError, TypeError, ValueError):
                pass  # Missing status is shown as unconfirmed, never as running.
        return result

    def poll(self) -> dict:
        if not os.path.lexists(self.path):
            self._previous = {}
            return {"mode": "off", "channels": []}
        try:
            self._roots()
            with self.lock:
                automatic, _, version = self.policy()
                if self._active != version:
                    self._previous = {}
                    self._active = version
                if not automatic:
                    self._previous = {}
                    return {"mode": "preview", "channels": []}
                result = super().poll()
                if result["mode"] == "automatic":
                    filed = sum(c["counts"].get("filed", 0) for c in result["channels"])
                    _write(
                        self.status_path, {"version": version, "at": time.time(), "filed": filed}
                    )
                return result
        except (OSError, ValueError, TypeError, AttributeError, KeyError):
            self._previous = {}
            log.warning("File inbox policy or scheduler status unavailable. Check local setup.")
            return {"mode": "invalid", "channels": []}
