"""How this copy of AgntSpace was installed, measured from where it runs.

Three update mechanisms exist: git for a source checkout, pip for a wheel,
and the desktop app's own updater. Each one only works on its own kind of
install. Before 2026-11-13 they were chosen by other signals: the automatic
git loop by operating system, the Update button by "is there a
pyproject.toml four folders up". A server started from a folder none of
them manages (a release directory on PYTHONPATH) then advertised an update,
ran pip into a place it never loads from, restarted as the old version, and
reported a restart timeout.

Everything that offers or applies an update asks this module first.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import site
import subprocess
import sys
import sysconfig
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

from agntspace.infra.process_flags import no_window_kwargs

SOURCE = "source"
PIP = "pip"
DESKTOP = "desktop"
UNMANAGED = "unmanaged"

# Why the Update button cannot act, as stable codes the page words itself.
BLOCKED_UNMANAGED = "unmanaged_install"
BLOCKED_DESKTOP = "desktop_app"
BLOCKED_NO_PIP = "no_pip"

_NAME_RE = re.compile(r'^name\s*=\s*"agntspace"\s*$', re.MULTILINE)

# What a fresh interpreter in this environment would load. Run with the
# server's own environment, so PYTHONPATH and the working directory count
# exactly as they will for the restarted process.
_PROBE = (
    "import json, importlib.metadata as m, agntspace;"
    "print(json.dumps({'version': m.version('agntspace'), 'file': agntspace.__file__}))"
)


@dataclass(frozen=True)
class InstallInfo:
    kind: str
    package_dir: Path
    blocked: str = ""

    @property
    def can_self_update(self) -> bool:
        return not self.blocked


@dataclass(frozen=True)
class LoadedInstall:
    """What a new process would import: the version and the package folder."""

    version: str
    package_dir: Path


def _same(a: Path, b: Path) -> bool:
    return os.path.normcase(str(a)) == os.path.normcase(str(b))


def running_package_dir() -> Path:
    """The ``agntspace`` package folder this process imported."""
    import agntspace

    return Path(agntspace.__file__).resolve().parent


def source_pyproject(package_dir: Path) -> Path | None:
    """``server/pyproject.toml`` when ``package_dir`` is ``server/src/agntspace``.

    The file must declare the ``agntspace`` project. A wheel unpacked beside
    some other project's pyproject.toml is not a source checkout of this one.
    """
    if package_dir.name != "agntspace" or package_dir.parent.name != "src":
        return None
    candidate = package_dir.parent.parent / "pyproject.toml"
    try:
        text = candidate.read_text(encoding="utf-8")
    except OSError:
        return None
    return candidate if _NAME_RE.search(text) else None


def source_checkout_root(package_dir: Path) -> Path | None:
    """The git checkout a source install runs from, or None.

    Only this answer lets code run git on the folder around the package.
    A wheel inside a virtual environment that sits in someone's own
    repository is inside a git checkout too, and it is not ours to pull.
    """
    pyproject = source_pyproject(package_dir)
    if pyproject is None:
        return None
    root = pyproject.parent.parent
    return root if (root / ".git").exists() else None


_VERSION_RE = re.compile(r'^version\s*=\s*"([^"]+)"', re.MULTILINE)


def running_version(package_dir: Path | None = None) -> str:
    """The version this process runs, without importing the application.

    A source tree answers from ``server/pyproject.toml``: ``git pull`` moves
    that file, and the metadata pip wrote at ``pip install -e`` time stays
    at the old number forever. Anything else answers from the installed
    metadata. ``"dev"`` when neither can say.
    """
    try:
        pyproject = source_pyproject(package_dir or running_package_dir())
        if pyproject is not None:
            match = _VERSION_RE.search(pyproject.read_text(encoding="utf-8"))
            if match:
                return match.group(1)
    except OSError:
        pass
    try:
        return metadata.version("agntspace")
    except metadata.PackageNotFoundError:
        return "dev"


def pip_site_dirs() -> list[Path]:
    """The folders ``python -m pip install`` writes to in this environment."""
    found: list[str] = []
    paths = sysconfig.get_paths()
    for key in ("purelib", "platlib"):
        value = paths.get(key)
        if value:
            found.append(value)
    try:
        found.extend(site.getsitepackages())
    except (AttributeError, OSError):
        pass
    try:
        user = site.getusersitepackages()
    except (AttributeError, OSError):
        user = ""
    if user:
        found.append(user)
    dirs: list[Path] = []
    for entry in found:
        try:
            resolved = Path(entry).resolve()
        except OSError:
            continue
        if not any(_same(resolved, seen) for seen in dirs):
            dirs.append(resolved)
    return dirs


def _dist_owns(package_dir: Path) -> bool:
    """True when the metadata pip would act on describes ``package_dir``."""
    try:
        dist = metadata.distribution("agntspace")
        located = Path(str(dist.locate_file("agntspace"))).resolve()
    except (metadata.PackageNotFoundError, OSError, ValueError):
        return False
    return _same(located, package_dir)


def installed_from_file(dist: metadata.Distribution | None = None) -> str:
    """The file or URL a pip install came from, or "" when it came from an index.

    pip writes ``direct_url.json`` (PEP 610) into the dist-info for an install
    from a path or URL, and never for one from PyPI. A wheel built from an
    unreleased commit and installed with pip therefore reads as an ordinary
    pip install everywhere else in this module, under a released version
    number (2026-11-23: production ran such a wheel labelled 1.282.2). An
    editable install also has the file; it is a source install and reported
    as one, so it returns "" here.
    """
    try:
        dist = dist or metadata.distribution("agntspace")
        raw = dist.read_text("direct_url.json")
    except (metadata.PackageNotFoundError, OSError, ValueError):
        return ""
    if not raw:
        return ""
    try:
        data = json.loads(raw)
    except ValueError:
        return ""
    if not isinstance(data, dict):
        return ""
    dir_info = data.get("dir_info")
    if isinstance(dir_info, dict) and dir_info.get("editable"):
        return ""
    url = data.get("url")
    return url if isinstance(url, str) else ""


def detect_install(
    package_dir: Path | None = None,
    *,
    frozen: bool | None = None,
    site_dirs: list[Path] | None = None,
    dist_owns: bool | None = None,
    has_pip: bool | None = None,
) -> InstallInfo:
    """Classify the running install. Keyword arguments exist for tests."""
    pkg = (package_dir or running_package_dir()).resolve()
    is_frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    if is_frozen:
        return InstallInfo(DESKTOP, pkg, BLOCKED_DESKTOP)
    if source_checkout_root(pkg) is not None:
        return InstallInfo(SOURCE, pkg)
    dirs = pip_site_dirs() if site_dirs is None else site_dirs
    in_site = any(_same(pkg.parent, entry) for entry in dirs)
    owned = _dist_owns(pkg) if dist_owns is None else dist_owns
    if not (in_site and owned):
        return InstallInfo(UNMANAGED, pkg, BLOCKED_UNMANAGED)
    pip_present = (importlib.util.find_spec("pip") is not None) if has_pip is None else has_pip
    if not pip_present:
        return InstallInfo(PIP, pkg, BLOCKED_NO_PIP)
    return InstallInfo(PIP, pkg)


def blocked_reason(info: InstallInfo) -> str:
    """One sentence for the CLI and the route: why Update cannot act here."""
    if info.blocked == BLOCKED_DESKTOP:
        return "The desktop app installs its own updates."
    if info.blocked == BLOCKED_NO_PIP:
        return (
            "This install has no pip, so AgntSpace cannot upgrade itself. "
            "Upgrade it with the tool that installed it, for example "
            "`uv tool upgrade agntspace` or `pipx upgrade agntspace`."
        )
    if info.blocked == BLOCKED_UNMANAGED:
        return (
            f"This server runs from {info.package_dir}, which pip does not manage. "
            "Update it the way it was installed."
        )
    return ""


def probe_loaded_install(*, timeout: int = 60) -> LoadedInstall | None:
    """Ask a fresh interpreter what it would import. None when it cannot say."""
    try:
        result = subprocess.run(
            [sys.executable, "-c", _PROBE],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            **no_window_kwargs(),
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    lines = [line for line in (result.stdout or "").splitlines() if line.strip()]
    if not lines:
        return None
    try:
        payload = json.loads(lines[-1])
        return LoadedInstall(str(payload["version"]), Path(str(payload["file"])).resolve().parent)
    except (ValueError, KeyError, TypeError, OSError):
        return None


def version_tuple(value: str) -> tuple[int, ...]:
    try:
        return tuple(int(part) for part in value.split("."))
    except (ValueError, AttributeError):
        return (0,)


def upgrade_landed(
    loaded: LoadedInstall | None,
    *,
    running_dir: Path,
    from_version: str,
) -> str:
    """Empty when the restart will load a newer version; otherwise the reason.

    pip exiting 0 says pip finished. It does not say the new code is what
    this server starts from, and it does not say anything newer was
    installed at all.
    """
    if loaded is None:
        return (
            "pip finished, but AgntSpace could not confirm which version a restart "
            "would load. The server was not restarted."
        )
    if not _same(loaded.package_dir, running_dir):
        return (
            f"pip finished, but a restart would load AgntSpace from {loaded.package_dir}, "
            f"not from {running_dir} where this server runs. The server was not restarted."
        )
    if version_tuple(loaded.version) <= version_tuple(from_version):
        return (
            f"pip finished without installing a newer version (still v{loaded.version}). "
            "The server was not restarted."
        )
    return ""
