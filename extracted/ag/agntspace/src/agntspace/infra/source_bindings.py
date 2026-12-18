"""Read the current user's Windows sync registrations without opening a mount.

Account, provider and shell records must agree. A TeamSite folder shortcut is
only corroborating evidence: its provider registration can survive a rename
and its current path needs a separate stable-ID match in OneDrive metadata.
Local registrations do not attest current remote permissions or sync health.
"""

from __future__ import annotations

import base64
import hashlib
import re
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote, urlsplit
from uuid import UUID

_ACCOUNTS = r"Software\Microsoft\OneDrive\Accounts"
_PROVIDERS = r"Software\SyncEngines\Providers\OneDrive"
_SHELL = r"Software\Microsoft\Windows\CurrentVersion\Explorer\SyncRootManager"


@dataclass(frozen=True)
class Binding:
    kind: str
    root: Path = field(repr=False)
    authority: str = field(repr=False)
    site: str = field(repr=False)
    verified: bool
    reason: str
    account: str = field(default="", repr=False)
    scope_id: str = field(default="", repr=False)


@dataclass(frozen=True)
class _ShellRoot:
    account: str
    scope: str
    cid: str
    root: str


def _fingerprint(*components: str) -> str:
    # Components are validated ASCII tokens. Neither directory names nor
    # mutable BusinessN account slots participate in the namespace.
    return hashlib.sha256(
        "\0".join(("agntspace.sources.v1", *components)).encode("ascii")
    ).hexdigest()


def _drive_bytes(drive_id: str) -> bytes:
    if not re.fullmatch(r"b![A-Za-z0-9_-]{64}", drive_id):
        raise ValueError("unrecognized drive identifier")
    raw = base64.urlsafe_b64decode(drive_id[2:])
    if any(not any(raw[i : i + 16]) for i in (0, 16, 32)):
        raise ValueError("missing drive component")
    return raw


def sharepoint_identity(business_authority: str, drive_id: str) -> tuple[str, str]:
    """Namespace a library and its parent web to one verified business drive.

    The supported OneDrive registration carries three 16-byte identifiers
    (site, web, list). Preserve byte order across sources. Reject other forms.
    """
    if not re.fullmatch("[0-9a-f]{64}", business_authority):
        raise ValueError("invalid business authority")
    raw = _drive_bytes(drive_id)
    return (
        _fingerprint("sharepoint", business_authority, drive_id),
        _fingerprint("site", business_authority, raw[:32].hex()),
    )


def _path(raw: str) -> PureWindowsPath | None:
    path = PureWindowsPath(raw)
    if not re.fullmatch(r"[a-zA-Z]:", path.drive) or not path.is_absolute() or len(path.parts) < 2:
        return None
    if any(part.endswith((" ", ".")) or ":" in part or "\0" in part for part in path.parts[1:]):
        return None
    return path


def _origin(raw: str) -> tuple[str, str]:
    url = urlsplit(raw)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.hostname != url.netloc.lower()
        or url.query
        or url.fragment
        or "\\" in raw
    ):
        raise ValueError("invalid sync origin")
    path = unquote(url.path).rstrip("/")
    if "\\" in path or any(p in {".", ".."} for p in path.split("/")):
        raise ValueError("invalid sync path")
    return url.hostname, path


def _provider_host(provider: dict[str, str]) -> str:
    host, site = _origin(provider.get("WebUrl", ""))
    namespace, library = _origin(provider.get("UrlNamespace", ""))
    if not site or host != namespace or not library.startswith(site + "/"):
        raise ValueError("library outside provider web")
    return host


def _shell_matches(
    roots: list[_ShellRoot],
    account: str,
    scope: str,
    cid: str,
    path: PureWindowsPath,
) -> bool:
    matches = [
        r
        for r in roots
        if _path(r.root) == path or (r.account == account and r.scope.lower() == scope.lower())
    ]
    if len(matches) != 1:
        return False
    r = matches[0]
    return (
        r.account == account
        and r.scope.lower() == scope.lower()
        and r.cid.lower() == cid
        and _path(r.root) == path
    )


def _account_authority(
    kind: str,
    fields: dict[str, str],
    alias: dict[str, str],
    provider: dict[str, str],
    path: PureWindowsPath,
    cid: str,
) -> str:
    drive = alias.get("GraphDriveId", "")
    if (
        alias.get("LibraryType") != "personal"
        or _path(alias.get("MountPoint", "")) != path
        or alias.get("CID", "").lower() != cid
        or not cid
    ):
        raise ValueError("account registration mismatch")
    if kind == "personal":
        if not re.fullmatch("[0-9a-f]{16}", cid) or drive.lower() != cid or not int(cid, 16):
            raise ValueError("invalid consumer drive")
        return _fingerprint(kind, cid)
    tenant = UUID(fields.get("ConfiguredTenantId", ""))
    user = UUID(cid)
    if not tenant.int or not user.int:
        raise ValueError("invalid business identifiers")
    if (
        provider.get("LibraryType") != "mysite"
        or _path(provider.get("MountPoint", "")) != path
        or provider.get("GraphDriveId") != drive
        or _provider_host(provider) != _origin(fields.get("SPOResourceId", ""))[0]
    ):
        raise ValueError("business registration mismatch")
    _drive_bytes(drive)
    return _fingerprint(kind, tenant.hex, user.hex, drive)


def _unique(rows: list[Binding]) -> list[Binding]:
    paths = Counter(PureWindowsPath(str(r.root)) for r in rows)
    ids = Counter(r.authority for r in rows if r.authority)
    return [
        replace(r, verified=False, authority="", site="", reason="ambiguous_registration")
        if paths[PureWindowsPath(str(r.root))] > 1 or ids[r.authority] > 1
        else r
        for r in rows
    ]


def _bindings(
    accounts: dict[str, dict[str, str]],
    scopes: dict[str, dict[str, str]],
    providers: dict[str, dict[str, str]],
    shell: list[_ShellRoot],
) -> list[Binding]:
    rows = []
    for name, fields in accounts.items():
        path = _path(fields.get("UserFolder", ""))
        if path is None:
            continue
        kind = "personal" if name == "Personal" else "business"
        root = Path(str(path))
        cid = fields.get("cid", "").lower()
        keys = [k for k, v in scopes[name].items() if _path(v) == path]
        if (
            len(keys) != 1
            or not re.fullmatch("[a-fA-F0-9]{32}", keys[0])
            or not _shell_matches(shell, name, keys[0], cid, path)
        ):
            rows.append(Binding(kind, root, "", "", False, "scope_mismatch", name))
            continue
        scope = keys[0]
        try:
            authority = _account_authority(
                kind,
                fields,
                providers.get(name, {}),
                providers.get(scope, {}),
                path,
                cid,
            )
        except ValueError:
            rows.append(Binding(kind, root, "", "", False, "account_mismatch", name))
            continue
        rows.append(Binding(kind, root, authority, "", True, "verified", name, scope))

    rows = _unique(rows)
    for scope, provider in providers.items():
        if provider.get("LibraryType") != "teamsite":
            continue
        path = _path(provider.get("MountPoint", ""))
        if path is None:
            continue
        root = Path(str(path))
        try:
            host = _provider_host(provider)
            candidates = [
                r
                for r in rows
                if r.verified
                and r.kind == "business"
                and _origin(accounts[r.account].get("TeamSiteSPOResourceId", ""))[0] == host
            ]
            if len(candidates) != 1 or not re.fullmatch("[a-fA-F0-9]{32}", scope):
                raise ValueError("ambiguous site")
            parent = candidates[0]
            account = parent.account
            authority, site = sharepoint_identity(
                parent.authority, provider.get("GraphDriveId", "")
            )
        except ValueError:
            rows.append(Binding("sharepoint", root, "", "", False, "site_mismatch"))
            continue

        folder = provider.get("IsFolderScope")
        if folder == "1" and PureWindowsPath(str(parent.root)) in path.parents:
            rows.append(
                Binding("sharepoint", root, authority, site, False, "folder_scope", account, scope)
            )
        elif (
            folder == "0"
            and _path(scopes[account].get(scope, "")) == path
            and _shell_matches(shell, account, scope, accounts[account]["cid"].lower(), path)
        ):
            rows.append(
                Binding("sharepoint", root, authority, site, True, "verified", account, scope)
            )
        else:
            rows.append(Binding("sharepoint", root, "", "", False, "scope_mismatch", account))
    return _unique(rows)


def discover() -> list[Binding]:
    """Read selected HKCU and HKLM fields. Missing evidence grants no access."""
    try:
        import winreg as reg
    except ImportError:
        return []

    user, machine = reg.HKEY_CURRENT_USER, reg.HKEY_LOCAL_MACHINE

    def keys(hive, path):
        try:
            with reg.OpenKey(hive, path, 0, reg.KEY_READ | reg.KEY_WOW64_64KEY) as key:
                return [reg.EnumKey(key, i) for i in range(reg.QueryInfoKey(key)[0])]
        except FileNotFoundError:
            return []

    def read(hive, path, *fields):
        result = {}
        try:
            with reg.OpenKey(hive, path, 0, reg.KEY_READ | reg.KEY_WOW64_64KEY) as key:
                if not fields:  # scope cache only
                    for i in range(reg.QueryInfoKey(key)[1]):
                        name, value, _ = reg.EnumValue(key, i)
                        if isinstance(value, str):
                            result[name] = value
                for field_name in fields:
                    try:
                        value, _ = reg.QueryValueEx(key, field_name)
                    except FileNotFoundError:
                        continue
                    if isinstance(value, str):
                        result[field_name] = value
        except FileNotFoundError:
            pass
        return result

    try:
        accounts, scopes, shell = {}, {}, []
        for name in keys(user, _ACCOUNTS):
            if re.fullmatch(r"Personal|Business[0-9]+", name):
                path = _ACCOUNTS + "\\" + name
                accounts[name] = read(
                    user,
                    path,
                    "UserFolder",
                    "cid",
                    "ConfiguredTenantId",
                    "SPOResourceId",
                    "TeamSiteSPOResourceId",
                )
                scopes[name] = read(user, path + r"\ScopeIdToMountPointPathCache")
        providers = {
            k: read(
                user,
                _PROVIDERS + "\\" + k,
                "LibraryType",
                "MountPoint",
                "GraphDriveId",
                "CID",
                "UrlNamespace",
                "WebUrl",
                "IsFolderScope",
            )
            for k in keys(user, _PROVIDERS)
        }
        for key in keys(machine, _SHELL):
            match = re.fullmatch(
                r"OneDrive!(S-[0-9-]+)!(Personal|Business[0-9]+)\|([0-9a-fA-F]{32})", key
            )
            if match:
                sid, account, scope = match.groups()
                path = _SHELL + "\\" + key
                fields = read(machine, path, "Cid")
                folder = read(machine, path + r"\UserSyncRoots", sid)
                shell.append(_ShellRoot(account, scope, fields.get("Cid", ""), folder.get(sid, "")))
        return _bindings(accounts, scopes, providers, shell)
    except OSError:
        # Never pass a registry path or identifier through an error message.
        return []
