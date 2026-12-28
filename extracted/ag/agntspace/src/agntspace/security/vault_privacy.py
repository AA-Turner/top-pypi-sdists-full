"""Structural Vault policy. Only the private reader can open a strict source.

The old gate labels are aliases of logical service paths. This preserves
both their existing physical folders and the corresponding service reads.
"""
from __future__ import annotations

import posixpath
import re
import unicodedata
from typing import Any


class PrivateSourceUnavailable(FileNotFoundError):
    """Generic response for ordinary readers, without revealing the path."""


STRICT = "strictly_private"
PROTECTED = "protected"
PRIVATE_ROOT = "Strictly Private"  # arch:deterministic — reserved Vault directory, not an editable rule
_ALIASES = {"finances": "finance", "contacts": "collections/contacts"}


def canonical(path: str) -> str:
    """Compare whole path segments, including legacy names and Windows spellings."""
    path = unicodedata.normalize("NFC", path.replace("\\", "/").strip()).casefold()
    path = posixpath.normpath(path).strip("/")
    if path == ".":
        return ""
    first, _, tail = path.partition("/")
    # Both spellings occur in Files (physical) and model calls (logical).
    if first == "agntspace" and tail:
        return canonical(tail)
    if first.startswith("agntspace-"):
        first = first.removeprefix("agntspace-")
    return _ALIASES.get(first, first) + ("/" + tail if tail else "")


def reserved_private(path: str) -> bool:
    """The owner-only tree exists independently of a Contract's editable rules."""
    root = PRIVATE_ROOT.casefold()
    return root in str(path).casefold() and canonical(str(path)).partition("/")[0] == root


def policy_paths(raw: Any) -> list[str]:
    """Accept relative folders and individual files. Never silently drop a bad rule."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("Expected a list of Vault paths")
    paths: list[str] = []
    for value in raw:
        if not isinstance(value, str):
            raise ValueError("Expected a Vault path")
        path = value.strip().replace("\\", "/").rstrip("/")
        if (not path or re.search(r'[\x00-\x1f:*?"<>|\x7f]', path) or '~~~' in path
                or chr(96)*3 in path or any(not part or part.endswith((".", " "))
                                          for part in path.split("/"))):
            raise ValueError("Use a relative Vault path without empty or parent segments")
        if path not in paths:
            paths.append(path)
    return paths


_ARCHIVES = {".history", ".archive", ".archives", "_archives"}  # arch:deterministic — Vault version and snapshot directory names
_MIXED = {".trash", ".backups", "backups", ".snapshots"}  # arch:deterministic — mixed Vault containers without dependable original paths
_DATABASE = re.compile(r"\.(db|sqlite|sqlite3)(-wal|-shm|-journal)?$")


def is_copy(path: str) -> bool:
    """Private answers require a primary document, never a container or its metadata."""
    name = canonical(path)
    return bool(set(name.split("/")) & (_ARCHIVES | _MIXED) or _DATABASE.search(name))


def match(target: str, paths: list[str], *, tree: bool = False) -> str | None:
    """A whole-source read overlaps if either path contains the other."""
    target = canonical(target)
    # Snapshots can lose the original extension, folder or even filename.
    # Treat a history/archives directory as a read of the enclosing source.
    # Containers with no usable lineage cannot be sliced by logical path.
    parts = target.split("/")
    if paths and (set(parts) & _MIXED or _DATABASE.search(target)):
        return canonical(paths[0])
    for i, part in enumerate(parts):
        if part in _ARCHIVES:
            target = "/".join(parts[:i])
            tree = True
            break
    for path in paths:
        prefix = canonical(path)
        if prefix and (target == prefix or target.startswith(prefix + "/") or
                       (tree and (not target or prefix.startswith(target + "/")))):
            return prefix
    return None


def strict_enabled(rules: Any) -> bool:
    strict = getattr(rules, "strictly_private_dirs", None)
    return (getattr(rules, "privacy_invalid", False) is True or
            getattr(rules, "private_root_present", False) is True or
            (isinstance(strict, (list, tuple)) and bool(strict)))


def without_private_rules(text: str) -> str:
    """Remove private path labels from model identity, including malformed policy."""
    if not text or "strictly_private_dirs" not in text:
        return text
    import yaml

    from agntspace.security.contract_tiers import parse_permissions_block, replace_permissions_block

    data = parse_permissions_block(text)
    if not data or "strictly_private_dirs" not in data:
        return ""
    data.pop("strictly_private_dirs")
    safe = replace_permissions_block(text, yaml.safe_dump(data, sort_keys=False).strip())
    return "" if "strictly_private_dirs" in safe else safe


def private_result(vault, path: str) -> bool:
    # Rows may have been indexed before the privacy setting changed.
    contract = getattr(vault, "_privacy_contract", None)
    if strict_enabled(getattr(contract, "rules", None)) and path.casefold().startswith("messages:"):
        return True
    return (reserved_private(path) or path.casefold().endswith("contract.md")
            or getattr(vault, "private_source", lambda _: False)(path) is True)
