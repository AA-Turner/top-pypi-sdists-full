"""The small environment a `probe` that `-I` hides runs its service in: links to the same Python and to Probe's shared
files, one `.pth` file naming the package folders it uses, and a mark saying which `probe` it is for."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import shutil
import site
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from probe.foundation.own_python.hidden_install import HiddenInstall, get_pythonpath, is_same_folder
from probe.foundation.service_api import paths

if TYPE_CHECKING:  # its `importlib.metadata` is 40 ms: loaded only to look for packages, never by every `probe`
    from probe.foundation.own_python.borrowed_packages import Look

ENVS_DIRNAME = "python"  # beside runtime.json
PATH_FILE = "probe_own_python.pth"
MARK_FILE = paths.OWN_PYTHON_MARK
MARK_ABOUT = "Probe runs its service from here. Safe to delete: the next `probe` command makes it again."
#: In every release's mark; #8286's had no `image` and no `owner`, and its `machine` was the image's.
MARK_KEYS = frozenset({"package_dir", "user_base", "release", "python", "prefix", "machine"})
BORROWED_DIRNAME = "borrowed"
BOOT_SLACK_S = 86400.0  # a clock set right after the start
LOOK_PREFIX = "# "  # Python skips such a line of a `.pth` file
KEY_LEN = 16
RELEASE = "{}.{}".format(*sys.version_info)
USER_BASE_ENV = "PYTHONUSERBASE"
#: Under an install's data folder: the skills and plugins this release ships (`find_shipped_skills`).
SHARED_FOLDER = os.path.join("share", "probe-research")


class Source(NamedTuple):
    """Where a borrowed package was found."""

    name: str
    folder: str
    owner: int | None  # the folder's, a user id


class LastLook(NamedTuple):
    """What an environment remembers of the last look for packages (LOOK_PREFIX)."""

    borrowed: list[Source]
    looked_in: list | None = None  # each folder and its state (`_get_state`); None: never looked
    installed: list[str] = []  # this Python's own package folders then
    is_complete: bool = False
    leading: list[str] = []  # the borrowed folders that come before this Python's own: set by the first look
    links: list[list] = []  # [folder, its owner, the folder of links to it]: what this environment uses
    owner: int | None = None  # of the folder that holds this `probe`


def get_env(copy_name: str) -> Path:
    """One for each machine and base Python: on a home machines share, their module folders and Pythons differ."""
    name = "\0".join((copy_name, paths.machine_key(), os.path.realpath(get_base_python())))
    return paths.root_dir() / ENVS_DIRNAME / hashlib.sha256(os.fsencode(name)).hexdigest()[:KEY_LEN]


def read_mark(prefix: str) -> dict | None:
    """What an environment made here says of itself; None for any other."""
    try:
        with open(os.path.join(prefix, MARK_FILE), encoding="utf-8") as handle:
            mark = json.load(handle)
        return {"image": mark["machine"], **mark} if MARK_KEYS <= mark.keys() else None
    except (OSError, ValueError, AttributeError):
        return None


def _make_mark(hidden: HiddenInstall) -> dict:
    return {"about": MARK_ABOUT, "package_dir": os.path.abspath(hidden.package_dir), "user_base": hidden.user_base,
            "release": RELEASE, "python": get_base_python(), "prefix": os.path.abspath(sys.prefix),
            "machine": paths.machine_key(), "image": paths.install_key(), "owner": _get_owner(hidden.package_dir)}


def _write_mark(env: Path, hidden: HiddenInstall) -> None:
    beside = env / f"{MARK_FILE}.{os.getpid()}.{threading.get_ident()}.tmp"
    beside.write_text(json.dumps(_make_mark(hidden)), encoding="ascii")
    os.replace(beside, env / MARK_FILE)


def is_another_machines(env: Path | str) -> bool:
    """On a home machines share: is this environment for a service of another one (a clone of this one too)? Whichever
    release made it."""
    return paths.read_own_python_mark(Path(env)).get("machine") not in (None, paths.machine_key())


def get_base_python() -> str:
    """The Python an environment made here links to, named with its release where that name is there:
    `/usr/bin/python3` becomes the next release at a system upgrade."""
    mark = read_mark(sys.prefix)
    if mark is not None:
        return mark["python"]
    python = getattr(sys, "_base_executable", None) or sys.executable
    named = os.path.join(os.path.dirname(python), f"python{RELEASE}")
    with contextlib.suppress(OSError):
        if os.path.samefile(named, python):
            return named
    return python


def build_env(env: Path, hidden: HiddenInstall, earlier: str | None = None) -> None:
    """Built beside its place, then renamed there: a second `probe` starting now sees all of it or nothing. It borrows
    from where `earlier` did, or the last environment made here for the same `probe`."""
    import venv

    paths.private_dir(env.parent)
    before = [Path(earlier)] if earlier else _find_earlier(env, hidden)
    building = Path(tempfile.mkdtemp(prefix=f"{env.name}.", dir=env.parent))
    try:
        venv.EnvBuilder(symlinks=True).create(building)
        for script in (building / "bin").glob("[Aa]ctivate*"):  # for a shell: Probe runs this Python by its path
            script.unlink()
        for link in (building / "bin").glob("python*"):
            if os.path.isabs(os.readlink(link)):
                link.unlink()
                link.symlink_to(get_base_python())
        (building / SHARED_FOLDER).parent.mkdir(exist_ok=True)
        (building / SHARED_FOLDER).symlink_to(_find_shared_folder(hidden))
        _write_path_file(building, hidden, _read_look(before[0]) if before else LastLook([]))
        _write_mark(building, hidden)
        if env.exists() and not (env / "bin" / "python").exists():
            shutil.rmtree(env)  # its Python was removed (an upgrade): nothing can run from it
        with contextlib.suppress(OSError):  # another `probe` made it first
            os.rename(building, env)
        if not (env / "bin" / "python").exists():
            raise OSError(f"could not make {env}")
        for old in before:
            if old != env and not (old / "bin" / "python").exists() and not is_another_machines(old):
                shutil.rmtree(old, ignore_errors=True)
    finally:
        shutil.rmtree(building, ignore_errors=True)


def _find_earlier(env: Path, hidden: HiddenInstall) -> list[Path]:
    """The environments for the same `probe` and Python release on this machine or its clones (a container started again
    under another name), the last used first: a new patch release of Python gets a new one, which must not forget where
    packages were borrowed from."""
    made, found = _make_mark(hidden), []
    for other in env.parent.iterdir():
        mark = read_mark(str(other))
        if mark is not None and all(mark[name] == made[name] for name in ("package_dir", "user_base", "release", "image")):
            found.append(other)
    return sorted(found, key=lambda other: (other == env, not is_another_machines(other), _get_changed_at(str(_find_path_file(other)))), reverse=True)


def update_env(env: Path, hidden: HiddenInstall) -> None:
    """Look for its borrowed packages again when a folder they may be in has changed: a package was moved, or an update
    of Probe needs another. Another shell's PYTHONPATH counts only while a package is wanting: one job's own copies
    never replace those that work."""
    if not is_env_current(env, hidden):
        _write_mark(env, hidden)  # first: the other says whether both are written
        _write_path_file(env, hidden, _read_look(env))


def is_env_current(env: Path, hidden: HiddenInstall) -> bool:
    """Would a look for its borrowed packages, from this shell, find what the last one did?"""
    look = _read_look(env)
    return look.owner == _get_owner(hidden.package_dir) and look.looked_in == _get_state(hidden, _get_borrowable(hidden, look.borrowed, look.is_complete))


def get_read_paths() -> list[str]:
    """What this process's Python reads beyond its own `bin` and `lib` when it runs in an environment made here, for a
    jail to let through: never a whole borrowed folder, which holds a job's code too."""
    if read_mark(sys.prefix) is None:
        return []
    look = _read_look(Path(sys.prefix))
    links = [os.path.join(sys.prefix, linked) for folder, owner, linked in look.links if _get_owner(folder) == owner]
    linked = [os.path.realpath(entry) for folder in links for entry in Path(folder).iterdir()]
    return [os.path.join(sys.prefix, MARK_FILE), *links, *dict.fromkeys(linked), *look.installed]


def _get_installed_folders() -> list[str]:
    """This Python's own package folders, in its order."""
    return [*([site.getusersitepackages()] if site.ENABLE_USER_SITE else []), *site.getsitepackages()]


def _get_borrowable(hidden: HiddenInstall, until_now: list[Source], is_complete: bool = False) -> list[str]:
    """The folders borrowed from until now, then PYTHONPATH's (none where nothing is wanting). One that is someone
    else's by now (`/tmp/packages`, deleted and made again) is another folder."""
    known = [source.folder for source in until_now if _get_owner(source.folder) in (source.owner, None)]
    folders = dict.fromkeys([*known, *([] if is_complete else get_pythonpath())])
    return [folder for folder in folders if not is_same_folder(folder, hidden.package_dir)]


def _get_owner(folder: str) -> int | None:
    """None: the folder is not there."""
    try:
        return os.stat(folder).st_uid
    except OSError:
        return None


def _get_state(hidden: HiddenInstall, borrowable: list[str]) -> list[list]:
    """What says that a package came or went: each folder's last change, in the order looked in (one PYTHONPATH names
    again counts at both places)."""
    return [[folder, _get_changed_at(folder)] for folder in [hidden.package_dir, *_get_installed_folders(), *borrowable]]


def _get_changed_at(path: str) -> int:
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return 0


def _find_borrowed(hidden: HiddenInstall, borrowable: list[str], leading: list[str]) -> Look:
    """After the `leading` folders and this Python's own, so a later shell only adds what is wanting. Where that does
    not fit together: as this shell looks, whose own `probe` runs."""
    from probe.foundation.own_python.borrowed_packages import find_borrowed_packages

    installed = [hidden.package_dir, *_get_installed_folders()]
    leading = [folder for folder in borrowable if folder in leading]
    preferred = [hidden.package_dir, *leading, *installed, *borrowable]
    orders = (preferred, [*get_pythonpath(), *borrowable, *installed], [*borrowable, *installed])
    return find_borrowed_packages([list(dict.fromkeys(order)) for order in orders], borrowable)


def _write_path_file(env: Path, hidden: HiddenInstall, last: LastLook, *, is_again: bool = False) -> None:
    """The folders, and the look that found them, in one file: two `probe`s at once, or one stopped halfway, never leave
    the one of another look."""
    borrowable = _get_borrowable(hidden, last.borrowed)
    owners = {folder: _get_owner(folder) for folder in borrowable}
    seen = dict(_get_state(hidden, borrowable))  # before the look, so a change now counts
    # A `--user` Probe borrows only what it lacks; one on PYTHONPATH finds everything there first, as its first shell.
    leading = last.leading if last.looked_in is not None or hidden.user_base else borrowable
    found, is_complete = _find_borrowed(hidden, borrowable, leading)
    sources = [Source(name, package.folder, owners[package.folder]) for name, package in found.items()]
    missed, gone = _get_missed(hidden, last.borrowed, found, is_complete)
    known = [*sources, *(source for source in missed if source.folder in borrowable)]
    known = sorted(dict.fromkeys(known), key=lambda source: borrowable.index(source.folder))
    looked_in = _get_state(hidden, _get_borrowable(hidden, known, is_complete))
    state = [[folder, seen.get(folder, 0)] for folder, _ in looked_in]
    links = _make_links(env, sorted(sources, key=lambda source: borrowable.index(source.folder)))
    leading = [folder for folder in leading if any(source.folder == folder and source not in gone for source in known)]
    used = [[*source, linked] for source, linked in links.items()]
    owner = _get_owner(hidden.package_dir)
    look = json.dumps(LastLook(known, state, _get_installed_folders(), is_complete, leading, used, owner)._asdict())
    path = _find_path_file(env)
    beside = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    beside.write_text(f"{LOOK_PREFIX}{look}\n{_make_path_line(hidden, owner, links)}", encoding="ascii")
    _mark_links_used(env, last.links)
    os.replace(beside, path)
    if not is_again and not all((env / linked).is_dir() for linked in links.values()):
        _write_path_file(env, hidden, last, is_again=True)  # another `probe` just removed them as old
    _remove_old_links(env, {os.path.basename(os.path.dirname(linked)) for linked in links.values()})


def _get_missed(hidden: HiddenInstall, until_now: list[Source], found: dict,
                is_complete: bool) -> tuple[list[Source], list[Source]]:
    """While a folder is away (a shared disk): what was borrowed from it, until a shell that names folders has a fitting
    stand-in. While something is wanting: what is gone from its folder (pip is replacing it), until there is one. And
    with either, all that is still there to borrow, as a package that is away can't say what it needs, nor which
    version. Then those gone: their folder is looked in, but no longer first."""
    from probe.foundation.own_python.borrowed_packages import has_package

    names_folders = any(not is_same_folder(folder, hidden.package_dir) for folder in get_pythonpath())
    away = [source for source in until_now if _get_owner(source.folder) is None]
    here = {source: has_package(source.name, source.folder) for source in until_now if source not in away}
    replaced = {name for name, package in found.items() if package.is_fit}
    gone = [source for source in here if not here[source] and source.name not in replaced and not is_complete]
    missed = [source for source in until_now if source in gone or (away or gone) and (
        here[source] if source in here
        else not (names_folders and source.name in replaced))]
    return missed, gone


def _read_look(env: Path) -> LastLook:
    try:
        first = _find_path_file(env).read_text(encoding="ascii").split("\n")[0]
        look = LastLook(**json.loads(first.removeprefix(LOOK_PREFIX)))
        return look._replace(borrowed=[Source(*source) for source in look.borrowed])
    except (OSError, ValueError, TypeError):
        return LastLook([])


def _find_path_file(env: Path) -> Path:
    return next(env.glob("lib/python*/site-packages"), env) / PATH_FILE  # `python3.13t` on a free-threaded one


def _make_links(env: Path, sources: list[Source]) -> dict[tuple, str]:
    """`{(folder, its owner): the folder of links to what is borrowed from it, by its name in the environment}`. New
    ones where a link would differ: a service may be running from the last."""
    if not sources:
        return {}
    from probe.foundation.own_python.borrowed_packages import get_package_entries

    names: dict[tuple, list[str]] = {}
    for source in sources:
        names.setdefault((source.folder, source.owner), []).append(source.name)
    entries = {source: get_package_entries(packages, source[0]) for source, packages in names.items()}
    key = hashlib.sha256(json.dumps(list(entries.items())).encode()).hexdigest()[:KEY_LEN]
    links = env / BORROWED_DIRNAME / key
    if not links.exists():
        links.parent.mkdir(exist_ok=True)
        building = Path(tempfile.mkdtemp(prefix=f"{key}.", dir=links.parent))
        for index, ((folder, _), tops) in enumerate(entries.items()):
            (building / str(index)).mkdir()
            for top in tops:
                (building / str(index) / top).symlink_to(Path(folder, top))
        with contextlib.suppress(OSError):  # another `probe` made it first
            os.rename(building, links)
        shutil.rmtree(building, ignore_errors=True)
    else:
        with contextlib.suppress(OSError):
            os.utime(links)  # used again: `_remove_old_links` of another `probe` leaves them
    return {source: f"{BORROWED_DIRNAME}/{key}/{index}" for index, source in enumerate(names)}


def _mark_links_used(env: Path, links: list[list]) -> None:
    """Until now: a process that started before may import from them for as long as it runs."""
    for _, _, linked in links:
        with contextlib.suppress(OSError):
            os.utime((env / linked).parent)


def _remove_old_links(env: Path, named: set[str]) -> None:
    """Those last used before this machine started: nothing that runs can have them. Moved aside first, so another
    `probe` that is about to name one sees that it is gone."""
    oldest = time.time() - time.clock_gettime(getattr(time, "CLOCK_BOOTTIME", time.CLOCK_MONOTONIC)) - BOOT_SLACK_S
    for folder in env.glob(f"{BORROWED_DIRNAME}/*"):
        if folder.name not in named and _get_changed_at(str(folder)) / 1e9 < oldest:
            with contextlib.suppress(OSError):
                aside = Path(tempfile.mkdtemp(prefix="old.", dir=folder.parent))
                os.rename(folder, aside)
                shutil.rmtree(aside, ignore_errors=True)


def _make_path_line(hidden: HiddenInstall, owner: int | None, links: dict[tuple, str]) -> str:
    """`addsitedir` for the folders this Python reads `.pth` files in; one on PYTHONPATH gets none read, as there. No
    comprehension: before Python 3.12 one can't see the line's own `import`."""
    installed = _get_installed_folders()
    steps = ["import os, site, sys"]
    if hidden.user_base and os.environ.get(USER_BASE_ENV):  # an update the service runs itself has pip install there
        steps.append(f"os.environ.setdefault({USER_BASE_ENV!r}, {hidden.user_base!a})")
    is_still = "os.path.isdir({0!a}) and os.stat({0!a}).st_uid == {1}".format  # at every start: it may be another's now
    for (folder, its_owner), linked in links.items():
        steps.append(f"{is_still(folder, its_owner)} and sys.path.append(os.path.join(sys.prefix, {linked!a}))")
    if not any(is_same_folder(hidden.package_dir, folder) for folder in installed):
        steps.append(f"{is_still(hidden.package_dir, owner)} and sys.path.append({hidden.package_dir!a})")
    for folder in dict.fromkeys(installed):
        is_users = folder == site.getusersitepackages()
        steps.append(f"{is_still(folder, _get_owner(folder))} and site.addsitedir({folder!a})" if is_users
                     else f"site.addsitedir({folder!a})")
    return "; ".join(steps) + "\n"


def _find_shared_folder(hidden: HiddenInstall) -> str:
    """Where pip put this `probe`'s shared files: the user base, the `--target` folder, or `--prefix`'s, three up."""
    package_dir = os.path.abspath(hidden.package_dir)
    roots = [hidden.user_base] if hidden.user_base else [package_dir, os.path.abspath(f"{package_dir}/../../..")]
    folders = [os.path.join(os.path.abspath(root), SHARED_FOLDER) for root in roots]
    return next(filter(os.path.isdir, folders), folders[0])
