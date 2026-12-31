"""The Python this install records in `runtime.json`. The service, its children, the hooks and the OS keeper all run
it with `-I`, which hides a `probe` that `pip install --user` or PYTHONPATH put there (`hidden_install`). Such an
install gets a small environment of its own (`environment`). Nothing is copied, so a `pip install --user -U` counts
there too. Every other install records the Python it runs on."""

from __future__ import annotations

import contextlib
import json
import os
import site
import sys

from probe.foundation.installed_packages.installed_packages import is_package_installed
from probe.foundation.own_install import is_own_folder, is_own_install
from probe.foundation.own_python.environment import (
    RELEASE,
    build_env,
    get_base_python,
    get_env,
    is_another_machines,
    is_env_current,
    read_mark,
    update_env,
)
from probe.foundation.own_python.hidden_install import HiddenInstall, find_hidden_install, is_same_folder
from probe.foundation.own_python.locate import find_installed_package_dir, find_isolated_package_dir
from probe.foundation.service_api import cli_runtime, paths, start
from probe.foundation.service_api.lasting_python import is_launcher_copy

#: In runtime.json: a job's Probe that stands in until a person's `probe` command.
STAND_IN_KEY = "is_stand_in"


def get_own_python() -> str:
    """The Python this install records; its environment may not be made yet (`make_own_python`)."""
    return sys.executable if _find_hidden() is None else str(get_env(get_copy_name()) / "bin" / "python")


def is_own_python_current() -> bool:
    """Does `get_own_python` run, with every package this shell could give it?"""
    hidden = _find_hidden()
    return os.path.exists(get_own_python()) and (hidden is None or is_env_current(get_env(get_copy_name()), hidden))


def make_own_python(earlier: str | None = None) -> str:
    """`get_own_python`, its environment made where it is missing or its Python is gone, else brought up to date. While
    Probe is being uninstalled one that is there serves as it is, and none is made (OSError). A new one borrows from
    where the environment of the Python `earlier` did, too."""
    hidden, python = _find_hidden(), get_own_python()
    is_made = os.path.exists(python)
    if hidden is not None and start.uninstall_barrier() is not None:
        if not is_made:
            raise OSError(start.UNINSTALLING_MESSAGE)
    elif hidden is not None and not is_made:
        build_env(get_env(get_copy_name()), hidden, earlier and _get_prefix(earlier))
    elif hidden is not None:
        with contextlib.suppress(OSError):  # a home gone read-only or full: it serves as it is
            update_env(get_env(get_copy_name()), hidden)
    return python


def write_own_python(version: str, *, is_stand_in: bool = False) -> None:
    """Record this install's Python, whatever is recorded. While Probe is being uninstalled, nothing is made either. One
    that is no person's (`_is_a_persons`) only ever stands in."""
    is_stand_in = is_stand_in or not _is_a_persons()
    if start.uninstall_barrier() is None:
        _write_record(make_own_python(), version, is_stand_in=is_stand_in)


def _write_record(python: str, version: str, *, is_stand_in: bool) -> None:
    cli_runtime.write_runtime(python, version, **({STAND_IN_KEY: True} if is_stand_in else {}))


def _is_stand_in_recorded() -> bool:
    return _read_record().get(STAND_IN_KEY) is True


def _read_record() -> dict:
    try:
        record = json.loads(paths.runtime_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def record_own_python(version: str) -> None:
    """Record this install's Python where none is recorded, or where the recorded one is this install's to replace."""
    recorded = start.runtime_python()
    if recorded is None or _needs_replacing(recorded):
        write_own_python(version)
    elif _is_moved(recorded):
        write_own_python(version, is_stand_in=_is_stand_in_recorded())
    else:
        _update_own_env(recorded)
        _refresh_record(version)


def _refresh_record(version: str) -> None:
    """The record this install wrote on this machine, after an upgrade in place: what else it says (`cli_runtime`) may
    have changed. Never another machine's on a shared home, which would trade it at every command."""
    record, python = _read_record(), os.path.abspath(get_own_python())
    if record.get("python") == python and record.get("machine") in (None, paths.install_key()):
        with contextlib.suppress(OSError):  # the older record names this same Python, which is all a command needs
            _write_record(python, version, is_stand_in=_is_stand_in_recorded())


def owns_record() -> bool:
    """Is the machine's recorded Python this install's to use or to replace (none recorded counts)? Any other is
    another copy's, and this one runs a service of its own (D13)."""
    recorded = start.runtime_python()
    return (recorded is None or _needs_replacing(recorded)
            or (_is_own(recorded) and not _is_another_copys(recorded)))


def find_other_copy() -> str | None:
    """The folder of the Probe this machine runs, where it is not Probe's own install; None: it is, or none runs."""
    recorded = start.runtime_python()
    if recorded is None or is_own_folder(_get_prefix(recorded)):
        return None
    mark = read_mark(_get_prefix(recorded))
    return _get_prefix(recorded) if mark is None else mark["package_dir"]


def repair_recorded_python() -> None:
    """The SDK's half: the recorded Python finds no `probe`, so its service would not start and a job would wait for
    it. It never records a CLI where none was, nor this install where it is the SDK alone. One on PYTHONPATH only
    stands in: whose the broken record was can't be told, and one job's Probe is not the machine's. Never raises: a job
    goes on."""
    from probe.foundation.version.version import read_installed_version

    with contextlib.suppress(Exception):
        recorded = start.get_cli_python()
        if recorded is None or not is_package_installed(start.MACHINE_MODULE):
            return
        version = read_installed_version() or ""
        if _is_blind(recorded):
            write_own_python(version, is_stand_in=is_on_pythonpath())
        elif _is_moved(recorded):
            write_own_python(version, is_stand_in=_is_stand_in_recorded())
        else:
            _update_own_env(recorded)


def is_in_user_site() -> bool:
    """Did `pip install --user` put this `probe` here?"""
    hidden = _find_install_here()
    return hidden is not None and hidden.user_base is not None


def is_on_pythonpath() -> bool:
    """Is this `probe` in a folder only PYTHONPATH names (`pip install --target`, a checkout)?"""
    hidden = _find_install_here()
    return hidden is not None and hidden.user_base is None


def get_copy_name() -> str:
    """What tells this copy of Probe from every other: its environment, and for one that `-I` hides, which many can
    share an environment, its Python release and folder too."""
    hidden, prefix = _find_hidden(), os.path.realpath(sys.prefix)
    return prefix if hidden is None else "\0".join((prefix, RELEASE, os.path.realpath(hidden.package_dir)))


def get_install_folder() -> str:
    """Where this `probe` is installed, for a person: its environment, or the folder holding it where that is
    elsewhere."""
    package_dir, prefix = start.get_package_dir(), os.path.realpath(sys.prefix)
    if package_dir is None or os.path.realpath(package_dir).startswith(prefix.rstrip(os.sep) + os.sep):
        return sys.prefix
    return package_dir


def _find_hidden() -> HiddenInstall | None:
    """This `probe` when `-I` hides it; None when it does not, or when this process runs in an environment made
    here."""
    return find_hidden_install() if read_mark(sys.prefix) is None else None


def _find_install_here() -> HiddenInstall | None:
    """`_find_hidden`, from inside its environment too."""
    mark = read_mark(sys.prefix)
    return find_hidden_install() if mark is None else HiddenInstall(mark["package_dir"], mark["user_base"])


def _update_own_env(recorded: str) -> None:
    if recorded == get_own_python():
        make_own_python()


# -- whose the recorded Python is ----------------------------------------------


def _is_own(python: str) -> bool:
    """Is `python` the one this install records, this interpreter, or one of its environment? The path as run, never
    resolved: two venvs' `bin/python` are links to one base interpreter. A framework build (Homebrew's) runs from a
    `bin/` outside its `sys.prefix`, so its own path counts too."""
    try:
        if os.path.abspath(python) in (os.path.abspath(sys.executable), os.path.abspath(get_own_python())):
            return True
        mark, hidden = read_mark(_get_prefix(python)), _find_hidden()
        if mark is not None and hidden is not None:
            return _is_same_copy(mark, hidden)
        return is_same_folder(_get_prefix(python), sys.prefix)
    except OSError:
        return False


def _is_same_copy(mark: dict, hidden: HiddenInstall) -> bool:
    """Is it for this very `probe`? A `--user` one has its dependencies beside it, whichever environment runs it; one
    on PYTHONPATH uses that environment's."""
    return (mark["release"] == RELEASE and is_same_folder(mark["package_dir"], hidden.package_dir)
            and (hidden.user_base is not None or _is_same_base(mark)))


def _is_same_base(mark: dict) -> bool:
    """Is it for this process's environment and Python? One upgraded in place (Homebrew) keeps its name, while the
    folder it is in goes."""
    if os.path.exists(mark["prefix"]):
        return is_same_folder(mark["prefix"], sys.prefix)
    return os.path.realpath(mark["python"]) == os.path.realpath(get_base_python())


def _is_moved(recorded: str) -> bool:
    """Is `recorded` an environment of this very `probe` that no command brings up to date any more? Another machine
    made it, its base Python was upgraded in place, or the `probe` command runs on another Python since. Two Pythons of
    one release never trade it."""
    mark, hidden = read_mark(_get_prefix(recorded)), _find_hidden()
    if mark is None or hidden is None or recorded == get_own_python() or not _is_same_copy(mark, hidden):
        return False
    is_upgraded = _is_same_base(mark) and os.path.realpath(mark["python"]) == os.path.realpath(get_base_python())
    return (is_another_machines(_get_prefix(recorded)) or is_upgraded
            or (hidden.user_base is not None and _is_user_command(hidden.user_base)))


def _needs_replacing(recorded: str) -> bool:
    return (_is_outranked(recorded) or _is_settling() or _is_superseded(recorded) or _is_blind(recorded)
            or _is_shadowed(recorded) or _is_needless(recorded))


def _is_needless(recorded: str) -> bool:
    """Is `recorded` an environment made for this very `probe`, which its own Python finds? 0.1073.0 took an editable
    install that PYTHONPATH names too for a hidden one; one can also be installed since."""
    mark = read_mark(_get_prefix(recorded))
    return (mark is not None and _find_install_here() is None and is_same_folder(mark["prefix"], sys.prefix)
            and is_same_folder(mark["package_dir"], start.get_package_dir())
            and is_same_folder(mark["package_dir"], find_isolated_package_dir(sys.executable)))


def _is_settling() -> bool:
    """Is a job's Probe standing in, and this the `probe` command of a person?"""
    return _is_stand_in_recorded() and _is_a_persons()


def _is_a_persons() -> bool:
    """One that pip or an environment put there is; one on PYTHONPATH may be a job's own, so only in a terminal; a
    launcher's temporary copy (`uvx`), which uv deletes, never."""
    return not is_launcher_copy(sys.prefix) and (not is_on_pythonpath() or any(map(os.isatty, range(3))))


def _is_outranked(recorded: str) -> bool:
    """Is this Probe's own install, and `recorded` another copy's (pip's, pipx's, a checkout's) or an older version of
    it? The one Probe keeps and updates is the machine's: over a pip install it stayed a second copy, and the old one
    ran on. Never over another own install (a second UV_TOOL_DIR), nor under a copy's own service."""
    return not paths.is_copy_root() and is_own_install() and not is_own_install(_get_prefix(recorded))


def _is_superseded(recorded: str) -> bool:
    """Is `recorded` the environment of this `--user` install under another Python release? There is one `probe` command
    for all of them, the last installed one's: only that takes over, never an older release's kept beside it. A folder
    on PYTHONPATH has no such command: two releases that work there stay two copies (D13)."""
    mark, hidden = read_mark(_get_prefix(recorded)), _find_hidden()
    if mark is None or hidden is None or hidden.user_base is None or _is_same_copy(mark, hidden):
        return False
    return is_same_folder(mark["user_base"], hidden.user_base) and _is_user_command(hidden.user_base)


def _is_user_command(user_base: str) -> bool:
    """Is this process the `probe` command pip put in the user base?"""
    try:
        return os.path.samefile(sys.argv[0], os.path.join(user_base, "bin", "probe"))
    except (OSError, IndexError):
        return False


def _is_blind(recorded: str) -> bool:
    """Did an older Probe record this install's Python without seeing that `-I` hides `probe` from it?"""
    hidden = _find_unmarked_twin(recorded)
    if hidden is None or find_isolated_package_dir(recorded) != "":
        return False
    return hidden.user_base is not None or not _is_another_copys(recorded)


def _is_shadowed(recorded: str) -> bool:
    """Does `recorded` find the system's `probe`, and this Python a `--user` one over it (`pip install -U` where pip
    may not write to the system's)? That one is the `probe` command."""
    hidden = _find_unmarked_twin(recorded)
    if hidden is None or hidden.user_base is None:
        return False
    found = find_isolated_package_dir(recorded)
    return bool(found) and any(is_same_folder(found, folder) for folder in site.getsitepackages())


def _is_another_copys(recorded: str) -> bool:
    """Is this Python recorded for a `probe` in another folder? Under one prefix (`/usr`) there can be many."""
    hidden = _find_unmarked_twin(recorded)
    if hidden is None:
        return False
    found = find_isolated_package_dir(recorded)
    if found == "" and hidden.user_base is None:  # a `--user` copy's record, which its own next command puts right
        found = find_installed_package_dir(recorded)
    return bool(found) and not is_same_folder(found, hidden.package_dir)


def _find_unmarked_twin(recorded: str) -> HiddenInstall | None:
    """This hidden install, where `recorded` is its own Python and not an environment made here."""
    hidden = _find_hidden()
    return hidden if hidden and read_mark(_get_prefix(recorded)) is None and _is_own(recorded) else None


def _get_prefix(python: str) -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(python)))
