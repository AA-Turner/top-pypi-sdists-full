"""Private folders (``gated_dirs`` in CONTRACT.md): which names match a
folder, and the one-time repair of the names the shipped contract carried.

The gate (``ContractEnforcer._gated_dir_of``) compares a name with LOGICAL
vault paths (``finance/2026-01/x.md``, ``collections/contacts/items/y.md``).
A name that is not a logical folder, or a folder inside one, therefore keeps
nothing from a cloud model, and nothing says so.

Until 2026-12-27 the shipped contract listed ``finances``, ``health``,
``companies`` and ``contacts`` (issue #595). None of them is a folder:
finance records live under ``finance``, contact cards under
``collections/contacts``, and there is no health or companies folder. A user
reading the contract believed their finances were private while the finance
tools answered cloud models. This module gives the Contract page its
"matches no folder" warning and repairs those four names once on an existing
vault, where they are still on the list and still match nothing.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import yaml

log = logging.getLogger(__name__)

#: The names the shipped contract carried before 2026-12-27 that matched no
#: folder, and the folder each one meant. A fact about a file this project
#: shipped, not a preference.  # arch:deterministic - history of the shipped contract
SHIPPED_RENAMED: dict[str, str] = {
    "finances": "finance",
    "contacts": "collections/contacts",
}
#: Shipped names with no folder to point at: removed.
SHIPPED_REMOVED: tuple[str, ...] = ("health", "companies")

#: Logical folders that hold the agent's own files, not the user's content:
#: not offered as private folders on the Contract page.
_INTERNAL_ROOTS = frozenset({"system", "memory"})

#: One-shot marker under ``agntspace/system/``. Written once the repair has
#: looked at the contract, whether or not it changed anything, so a name the
#: user adds later is never repaired away.
REPAIR_SENTINEL = ".private-folders-repaired"

_CONTRACT_PATH = "system/identity/CONTRACT.md"
_YAML_BLOCK_RE = re.compile(r"```yaml\s*\n(.*?)```", re.DOTALL)


def normalize(name: Any) -> str:
    """A private-folder name as the gate compares it: forward slashes, no
    surrounding whitespace or slashes (the same steps as ``_gated_dir_of``)."""
    return str(name or "").replace("\\", "/").strip().strip("/")


def matches_folder(paths: Any, name: Any) -> bool:
    """Whether ``name`` names a folder the gate can match.

    True for a logical vault folder or any folder inside one (``finance``,
    ``projects/acme``, ``collections/contacts``), even before it has files:
    whatever lands there is kept private, and a source that reads the whole
    parent folder is withheld already (``gated_folder_touching``). Otherwise
    true only when the name resolves to an existing folder inside
    ``agntspace/`` (``research``). ``paths`` None: nothing can be checked,
    so every name counts as matching and no warning is raised."""
    folder = normalize(name)
    if not folder:
        return False
    if paths is None:
        return True
    if folder.split("/", 1)[0] in paths.logical_roots():
        return True
    try:
        return paths.resolve(folder).is_dir()
    except (ValueError, TypeError, OSError):
        # PathEscape is a ValueError: a name that leaves the vault is no folder.
        return False


def unmatched(paths: Any, names: list[Any] | None) -> list[str]:
    """The names in ``names`` that match no folder, in list order."""
    return [str(n) for n in (names or []) if not matches_folder(paths, n)]


def names_to_warn(paths: Any, names: list[Any] | None) -> list[str]:
    """The private-folder names the Contract page warns about, in list order.

    A name is reported only when neither it nor the name ``vault_privacy``
    reads it as matches a folder: ``finances`` still keeps Finance private,
    so it is not reported, while ``health`` is. Names come back in that
    canonical form, the form the page lists them in, so its button that
    removes a name finds it. The repair keeps using ``unmatched``: it
    rewrites ``finances`` because no folder has that name."""
    from agntspace.security.vault_privacy import canonical

    out: list[str] = []
    for raw in unmatched(paths, names):
        name = canonical(raw)
        if name and name not in out and not matches_folder(paths, name):
            out.append(name)
    return out


def content_folders(paths: Any) -> list[str]:
    """The folders that hold the user's content, as private-folder names:
    every logical folder on disk except the agent's own, then each
    collection (``collections/contacts``), which is a folder of its own."""
    if paths is None:
        return []
    out: list[str] = []
    for root in paths.logical_roots():
        if root in _INTERNAL_ROOTS:
            continue
        try:
            if paths.resolve(root).is_dir():
                out.append(root)
        except (ValueError, OSError):
            continue
    try:
        collections_dir = paths.resolve("collections")
        children = sorted(collections_dir.iterdir()) if collections_dir.is_dir() else []
    except (ValueError, OSError):
        children = []
    out.extend(
        f"collections/{child.name}"
        for child in children
        if child.is_dir() and not child.name.startswith(".")
    )
    return out


# ── The one-time repair ───────────────────────────────────────────────


@dataclass
class PrivateFolderRepair:
    """What the repair would change in one ``gated_dirs`` list."""

    before: list[Any]
    after: list[Any]
    renamed: dict[str, str] = field(default_factory=dict)
    removed: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.renamed or self.removed)

    def summary(self) -> str:
        """One English sentence for the activity log, naming every change."""
        parts = [f"'{old}' is now '{new}'" for old, new in self.renamed.items()]
        if self.removed:
            names = ", ".join(f"'{n}'" for n in self.removed)
            parts.append(f"removed {names} (no such folder)")
        changes = "; ".join(parts)
        newly = list(dict.fromkeys(self.renamed.values()))
        effect = ""
        if newly:
            effect = (
                " In cloud mode the agent keeps what is in "
                + " and ".join(newly)
                + " from cloud models; set them to Inherit on the Contract page to allow it."
            )
        return f"Private folders in your contract now match real folders: {changes}.{effect}"


def plan_repair(gated: list[Any], paths: Any) -> PrivateFolderRepair:
    """The repaired list: a shipped name that matches no folder becomes the
    folder it meant or is dropped. Every other entry is kept as written and
    in its place, the user's own entries included."""
    kept = {normalize(e) for e in gated if normalize(e) not in SHIPPED_RENAMED}
    after: list[Any] = []
    renamed: dict[str, str] = {}
    removed: list[str] = []
    for entry in gated:
        name = normalize(entry)
        if name in SHIPPED_RENAMED and not matches_folder(paths, name):
            target = SHIPPED_RENAMED[name]
            renamed[str(entry)] = target
            if target not in kept:
                after.append(target)
                kept.add(target)
            continue
        if name in SHIPPED_REMOVED and not matches_folder(paths, name):
            removed.append(str(entry))
            continue
        after.append(entry)
    return PrivateFolderRepair(before=list(gated), after=after, renamed=renamed, removed=removed)


class _IndentedDumper(yaml.SafeDumper):
    """Indent list items under their key (``  - finance``), the contract's style."""

    def increase_indent(self, flow: bool = False, indentless: bool = False):  # noqa: ANN201, ARG002
        return super().increase_indent(flow, False)


def _replace_gated_list(block: str, names: list[Any]) -> str:
    """``block`` (the YAML text inside the fence) with its ``gated_dirs`` key
    re-emitted by the YAML emitter. Every other line, comments included, is
    kept. Raises ValueError when the key is not found exactly once."""
    lines = block.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.startswith("gated_dirs:")]
    if len(starts) != 1:
        raise ValueError(f"gated_dirs appears {len(starts)} times in the permissions block")
    start = starts[0]
    end = start + 1
    while end < len(lines):
        line = lines[end]
        if line.strip() == "" or line[:1] in (" ", "\t") or line.startswith("-"):
            end += 1
            continue
        break
    while end > start + 1 and lines[end - 1].strip() == "":
        end -= 1
    emitted = yaml.dump(
        {"gated_dirs": list(names)},
        Dumper=_IndentedDumper,
        default_flow_style=False,
        sort_keys=False,
        allow_unicode=True,
    )
    return "".join(lines[:start]) + emitted + "".join(lines[end:])


def repair_contract_text(
    content: str, paths: Any, *, today: date,
) -> tuple[str | None, PrivateFolderRepair | None]:
    """``(new_content, repair)``. ``new_content`` is None when nothing is to
    change, or when the change could not be verified (the file is left as
    it is). Only the ``gated_dirs`` list and the frontmatter ``updated`` date
    change; the date goes through the frontmatter emitter."""
    from agntspace.vault.reader import set_frontmatter_fields

    match = _YAML_BLOCK_RE.search(content)
    if not match:
        return None, None
    block = match.group(1)
    try:
        data = yaml.safe_load(block)
    except yaml.YAMLError:
        return None, None
    if not isinstance(data, dict):
        return None, None
    gated = data.get("gated_dirs") or []
    if not isinstance(gated, list):
        return None, None
    repair = plan_repair(gated, paths)
    if not repair.changed:
        return None, repair
    try:
        new_block = _replace_gated_list(block, repair.after)
        new_data = yaml.safe_load(new_block)
    except (ValueError, yaml.YAMLError):
        log.warning("private folders: the permissions block could not be rewritten safely; left as it is")
        return None, repair
    others_same = isinstance(new_data, dict) and all(
        new_data.get(k) == v for k, v in data.items() if k != "gated_dirs"
    ) and set(new_data) == set(data) | {"gated_dirs"}
    if not others_same or (new_data.get("gated_dirs") or []) != repair.after:
        log.warning("private folders: the rewritten permissions block did not verify; left as it is")
        return None, repair
    new_content = content[: match.start(1)] + new_block + content[match.end(1):]
    new_content = set_frontmatter_fields(new_content, {"updated": today})
    if content.endswith("\n") and not new_content.endswith("\n"):
        new_content += "\n"
    return new_content, repair


async def repair_shipped_private_folders(
    *,
    paths: Any,
    writer: Any,
    contract: Any = None,
    activity_logger: Any = None,
    today: date | None = None,
) -> dict[str, Any]:
    """Boot step, run once per vault by the process that owns the defaults
    sync. Repairs the old shipped private-folder names that are still on the
    list and still match no folder, writes the contract through the vault
    writer, reloads the enforcer and logs a medium activity event naming the
    change. A contract without those names is not touched. Never raises."""
    import asyncio

    sentinel: Path = paths.resolve("system") / REPAIR_SENTINEL
    if sentinel.exists():
        return {"status": "already_done"}
    contract_file = paths.resolve(_CONTRACT_PATH)
    if not contract_file.is_file():
        return {"status": "no_contract"}
    if today is None:
        from agntspace.infra.timezone import now_local

        today = now_local().date()
    content = await asyncio.to_thread(contract_file.read_text, encoding="utf-8")
    new_content, repair = repair_contract_text(content, paths, today=today)
    result: dict[str, Any] = {"status": "unchanged"}
    if new_content is not None and repair is not None:
        await writer.awrite(_CONTRACT_PATH, new_content, trust_reason="private_folders_repair")
        if contract is not None:
            try:
                contract.reload()
            except Exception:  # noqa: BLE001 - the enforcer re-reads on mtime anyway
                log.debug("contract reload after the private-folder repair failed", exc_info=True)
        result = {
            "status": "repaired",
            "before": [str(x) for x in repair.before],
            "after": [str(x) for x in repair.after],
            "renamed": dict(repair.renamed),
            "removed": list(repair.removed),
        }
        if activity_logger is not None:
            try:
                activity_logger.log(
                    "contract",
                    "private_folders_repaired",
                    repair.summary(),
                    details={**result, "issue": "AgntSpace/AgntSpace#595"},
                    importance="medium",
                )
            except Exception:  # noqa: BLE001 - the event is a record, not the repair
                log.warning("private folders: the activity event was not recorded", exc_info=True)
        log.warning("Contract private folders repaired: %s", repair.summary())
    elif repair is not None and repair.changed:
        # The list needs the repair but the file could not be rewritten
        # safely: no sentinel, so the next boot tries again; the Contract
        # page shows the warning meanwhile.
        return {"status": "not_verified"}
    try:
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_text(
            json.dumps({"date": today.isoformat(), **result}, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except OSError:
        log.warning("private folders: the repair marker could not be written", exc_info=True)
    return result
