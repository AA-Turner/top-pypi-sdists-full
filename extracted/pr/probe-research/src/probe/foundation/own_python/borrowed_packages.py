"""The packages Probe needs that only PYTHONPATH's folders have. pip counts what is there as installed (a cluster's
`module load`), so `pip install --user` leaves them out; `-I` then hides them from the service. Each is linked on its
own: whatever else is in such a folder is some job's, and stays out of the service."""

from __future__ import annotations

import contextlib
import importlib
import os
import re
from collections.abc import Iterable, Iterator
from importlib import metadata
from typing import NamedTuple

PROBE_PACKAGES = ("probe-research", "probe-research-cli")
#: What every Probe runs on, then the parts a person may add (never `dev`, nor a trainer's).
PROBE_EXTRAS = frozenset({"all", "cli", "mcp"})
ADDED_EXTRAS = ("daemon", "mcp-http")
#: What reads a requirement as pip does. Neither is Probe's own to import: pip put this Probe here.
REQUIREMENT_READERS = ("packaging.requirements", "pip._vendor.packaging.requirements")
MAX_PASSES = 10  # two packages may never agree; pip would not have installed such
_REQUIREMENT = re.compile(r"\s*([\w.-]+)\s*(?:\[([^\]]*)\])?[^;]*(?:;(.*))?")
_EXTRA_MARKER = re.compile(r"""extra\s*==\s*['"]([^'"]+)['"]""")


class Need(NamedTuple):
    name: str
    extras: frozenset
    versions: str = ""  # `>=2.9,<3`


class Borrowed(NamedTuple):
    folder: str
    is_fit: bool  # its version is one Probe asks for; else the only one there is


class Look(NamedTuple):
    """What one look at the folders found."""

    packages: dict[str, Borrowed]
    is_complete: bool  # nothing Probe can use is missing or misfit: no other folder could add anything


def find_borrowed_packages(orders: list[list[str]], borrowable: list[str]) -> Look:
    """Each package Probe needs, directly or not, whose first fit is in a `borrowable` folder. The folders are looked
    in by the one of `orders` that leaves the fewest missing or misfit. A checkout has no list of what it needs: every
    package there."""
    ours = [next(filter(None, (_find_package(name, folder) for folder in orders[0])), None) for name in PROBE_PACKAGES]
    if not any(ours):
        names = map(_read_name, metadata.distributions(path=borrowable))
        first = [Need(name, frozenset()) for name in names if name]
        choices = [_settle_packages(first, order, borrowable) for order in orders]
        choices = [(_count_wanting(settled), 1, settled) for settled in choices]
    else:
        choices = [_settle_with_added(ours, order, borrowable) for order in orders]
    wanting, left_out, settled = min(choices, key=lambda choice: choice[:2])
    packages = {name: found for name, found in settled.items() if found and found.folder in borrowable}
    return Look(packages, is_complete=not wanting and not left_out)


def _settle_with_added(ours: list, order: list[str], borrowable: list[str]) -> tuple[int, int, dict]:
    """What Probe runs on, then each added part: one that is whole here, or that is installed and moves nothing Probe
    runs on. A job that has some of a part for itself changes nothing. First how many that Probe runs on are wanting,
    and how many parts are not whole."""
    first = [need for package in ours for need in _read_needs(package, PROBE_EXTRAS)]
    settled, left_out = _settle_packages(first, order, borrowable), 0
    wanting = _count_wanting(settled)
    for extra in ADDED_EXTRAS:
        added = [need for package in ours for need in _read_needs(package, frozenset({extra})) if need not in first]
        tried = _settle_packages([*first, *added], order, borrowable)
        is_whole = _count_wanting(tried) <= _count_wanting(settled)
        is_installed = any(found and found.folder not in borrowable
                           for found in (tried.get(_normalize_name(need.name)) for need in added))
        if is_whole or (is_installed and all(tried.get(name) == found for name, found in settled.items())):
            settled, first = tried, [*first, *added]
        left_out += not is_whole
    return wanting, left_out, settled


def _count_wanting(chosen: dict[str, Borrowed | None]) -> int:
    return sum(found is None or not found.is_fit for found in chosen.values())


def _settle_packages(first: list[Need], folders: list[str], borrowable: list[str]) -> dict[str, Borrowed | None]:
    """Another version asks for other versions: choose until none does."""
    chosen, versions = _choose_packages(first, folders, borrowable)
    for _ in range(MAX_PASSES):
        before = versions
        chosen, versions = _choose_packages(first, folders, borrowable, before)
        if versions == before:
            return chosen
    return {name: found and found._replace(is_fit=False) for name, found in chosen.items()}


def _choose_packages(
        first: list[Need], folders: list[str], borrowable: list[str], versions: dict | None = None) -> tuple[dict, dict]:
    """`{package: where, None for nowhere}` for these and all that they need, by the `versions` asked for (None: by what
    is asked on the way, Probe's own first); and the versions that those chosen ask for."""
    chosen: dict[str, Borrowed | None] = {}
    asked: dict[str, set[str]] = {}
    seen: set[Need] = set()
    waiting: list[Need] = []

    def add(needs: Iterable[Need]) -> None:
        for need in needs:
            if _normalize_name(need.name) not in map(_normalize_name, PROBE_PACKAGES):  # never another's code
                asked.setdefault(_normalize_name(need.name), set()).update(filter(None, [need.versions]))
                waiting.append(need)

    add(first)
    for need in waiting:  # it grows on the way
        if need in seen:
            continue
        seen.add(need)
        name = _normalize_name(need.name)
        wanted = (asked if versions is None else versions).get(name, ())
        found = chosen[name] = _choose_folder(name, ",".join(sorted(wanted)), folders, borrowable)
        if found is not None:
            add(_read_needs(_find_package(name, found.folder), need.extras))
    return chosen, asked


def has_package(name: str, folder: str) -> bool:
    return _find_package(name, folder) is not None


def get_package_entries(names: list[str], folder: str) -> list[str]:
    """The top names of these packages' files and folders in `folder`."""
    return sorted(set().union(*(_get_entries(name, folder) for name in names)))


def _choose_folder(name: str, versions: str, folders: list[str], borrowable: list[str]) -> Borrowed | None:
    """The first with a version that fits, else the first with any. Of the installed ones Python only ever imports the
    first."""
    having = [(folder, found) for folder in folders if (found := _find_package(name, folder))]
    hidden = [folder for folder, _ in having if folder not in borrowable][1:]
    having = [(folder, found) for folder, found in having if folder not in hidden]
    fitting = (Borrowed(folder, True) for folder, found in having if _is_fit(found, versions))
    return next(fitting, Borrowed(having[0][0], False) if having else None)


def _is_fit(package: metadata.Distribution, versions: str) -> bool:
    reader = _load_requirement_reader()
    if not versions or reader is None:
        return True
    try:
        return reader(f"it{versions}").specifier.contains(package.version, prereleases=True)
    except Exception:  # noqa: BLE001 -- a version no one can read (a vendor's build)
        return True


def _find_package(name: str, folder: str) -> metadata.Distribution | None:
    return next(iter(metadata.distributions(name=name, path=[folder])), None)


def _get_entries(name: str, folder: str) -> set[str]:
    """The top names of its files in `folder`: its own record's, else those named like it."""
    package = _find_package(name, folder)
    tops = {path.parts[0] for path in (package.files if package else None) or () if path.parts}
    entries = {top for top in tops - {"..", os.sep, "__pycache__"} if os.path.lexists(os.path.join(folder, top))}
    if any(not entry.endswith((".dist-info", ".egg-info")) for entry in entries):
        return entries
    listed = (package.read_text("top_level.txt") if package else None) or name
    modules = {_normalize_name(module) for module in listed.split()}
    return entries | {entry for entry in os.listdir(folder) if _normalize_name(re.split(r"[.-]", entry)[0]) in modules}


def _normalize_name(name: str) -> str:
    return re.sub(r"[-_.]+", "_", name).lower()


def _read_needs(package: metadata.Distribution | None, extras: frozenset) -> Iterator[Need]:
    reader = _load_requirement_reader()
    lines = None
    with contextlib.suppress(Exception):  # damaged: what it needs is not known
        lines = package.requires if package else None
    for line in lines or ():
        if reader is None:
            name, asked, marker = _REQUIREMENT.match(line).groups()
            of_extras = set(_EXTRA_MARKER.findall(marker or ""))
            if not of_extras or of_extras & extras:
                yield Need(name, frozenset(part.strip() for part in (asked or "").split(",") if part))
            continue
        with contextlib.suppress(Exception):  # a line no one can read: pip left it out too
            needed = reader(line)
            if needed.marker is None or any(needed.marker.evaluate({"extra": extra}) for extra in ("", *extras)):
                yield Need(needed.name, frozenset(needed.extras), str(needed.specifier))


def _read_name(package: metadata.Distribution) -> str | None:
    with contextlib.suppress(Exception):  # damaged, or half removed
        return package.metadata.get("Name")
    return None


def _load_requirement_reader():
    for name in REQUIREMENT_READERS:
        with contextlib.suppress(ImportError):
            return importlib.import_module(name).Requirement
    return None
