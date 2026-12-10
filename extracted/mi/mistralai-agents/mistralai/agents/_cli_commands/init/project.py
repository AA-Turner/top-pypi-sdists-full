"""The files `agents init` writes: every file the first `agents deploy` builds from, so one commit deploys.

`agents deploy` can write a Dockerfile, but not a `pyproject.toml`: it cannot know the project's
dependencies. A new project has none yet, so `init` can write them all.
"""

from __future__ import annotations

import json
import posixpath
import re
import shutil
import tomllib
from fnmatch import fnmatchcase
from importlib import resources
from importlib.metadata import version
from pathlib import Path, PurePosixPath
from string import Template

from packaging.version import InvalidVersion, Version

from mistralai.agents._cli_commands.init.model import DEFAULT_MODEL
from mistralai.vibe_agents.sdk.app import dockerfile

DISTRIBUTION = "mistralai-agents"
# Every extra, so each quickstart step works on the project. `cli`, `sessions-client` and `koyeb` are left out: they
# only keep old pins resolving, and add nothing the other extras and the package do not already install.
EXTRAS = ("bashkit", "cloud")
REQUIRES_PYTHON = ">=3.12,<3.15"
# The packages a user's uv `exclude-newer` cutoff can hide on the day of a release: the SDK, the harness
# it pins exactly, and every other Mistral package the two install, since a release can require one
# published shortly before it. tests/app/test_cli_init.py fails when this drifts from their requirements.
EXCLUDE_NEWER_EXEMPT = (
    DISTRIBUTION,
    "mistralai-vibe-harness",
    "mistralai",
    "mistralai-otel-observability",
    "mistralai-workflows",
    "mistralai-workflows-plugins-mistralai",
    "mistralai-workflows-plugins-triggers",
)

DOCS_URL = "https://docs.mistral.ai/studio/agents/overview"

# The control plane's agent name rule, which a folder and a Python project name also accept: lowercase
# letters, digits and hyphens, a letter or digit at both ends.
_NAME = re.compile(r"^[a-z0-9](?:[-a-z0-9]*[a-z0-9])?$")
_NAME_MAX_LENGTH = 63
# Windows reserves these names for devices, in any case, so it cannot create a folder with one.
_WINDOWS_DEVICE_NAMES = frozenset(
    ["con", "prn", "aux", "nul", *(f"com{n}" for n in range(1, 10)), *(f"lpt{n}" for n in range(1, 10))]
)

_TEMPLATES = resources.files(__package__).joinpath("templates")


class ProjectError(Exception):
    """`init` cannot create the project. Nothing has been written."""


def check_name(name: str) -> None:
    if len(name) > _NAME_MAX_LENGTH or not _NAME.match(name):
        raise ProjectError(
            f"{name!r} cannot name an agent. Use 1 to {_NAME_MAX_LENGTH} lowercase letters, digits and hyphens (-), "
            "starting and ending with a letter or digit."
        )
    if name in _WINDOWS_DEVICE_NAMES:
        raise ProjectError(f"{name!r} names a device on Windows, so it cannot name a folder. Choose another name.")


def check_folder(folder: Path) -> None:
    if folder.exists() and not folder.is_dir():
        raise ProjectError(f"{folder} exists and is not a folder. Choose another name.")
    if folder.is_dir() and any(folder.iterdir()):
        raise ProjectError(f"{folder} is not empty. `agents init` only creates a new project; choose another name.")


def check_workspace(folder: Path) -> None:
    """Refuse a folder that an enclosing uv workspace, such as a monorepo checkout, takes in as a member.

    uv locks a workspace's members in one uv.lock at its root, but `agents deploy` builds from the
    project's own. A workspace root takes in every folder its `[tool.uv.workspace]` members cover and its
    excludes do not, whatever pyproject.toml lies in between, so every enclosing workspace counts.
    """
    target = folder.resolve()
    for root in target.parents:
        workspace = _workspace(root / "pyproject.toml")
        if workspace is None:
            continue
        relative = target.relative_to(root)
        if _matches_any(relative.parts, workspace.get("members")) and not _matches_any(
            relative.parts, workspace.get("exclude")
        ):
            raise ProjectError(
                f"{folder} would be a member of the uv workspace of {root / 'pyproject.toml'}, which locks its "
                f"members at its root, but `agents deploy` builds from the project's own uv.lock. Add \""
                f'{relative.as_posix()}" to `exclude` under [tool.uv.workspace] there, then run `agents init` again.'
            )


def _workspace(pyproject: Path) -> dict[str, object] | None:
    """The `[tool.uv.workspace]` table of a pyproject.toml, or None. `uv lock` reports a file it cannot read."""
    try:
        table: object = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, ValueError):  # ValueError covers TOMLDecodeError and UnicodeDecodeError
        return None
    for key in ("tool", "uv", "workspace"):
        if not isinstance(table, dict):
            return None
        table = table.get(key)
    return table if isinstance(table, dict) else None


def _matches_any(parts: tuple[str, ...], patterns: object) -> bool:
    if not isinstance(patterns, list):
        return False
    return any(
        _matches(parts, PurePosixPath(posixpath.normpath(pattern)).parts)
        for pattern in patterns
        if isinstance(pattern, str)
    )


def _matches(parts: tuple[str, ...], pattern: tuple[str, ...]) -> bool:
    """Whether a path relative to a workspace root matches a members glob, one path component at a time."""
    if not pattern:
        return not parts
    if pattern[0] == "**":
        return any(_matches(parts[start:], pattern[1:]) for start in range(len(parts) + 1))
    return bool(parts) and fnmatchcase(parts[0], pattern[0]) and _matches(parts[1:], pattern[1:])


def sdk_version() -> str:
    """The released SDK version the project pins: the one running `init`, so the CLI and the project match.

    A dev or local build is not on PyPI, so a project pinning it could not be locked.
    """
    installed = version(DISTRIBUTION)
    try:
        parsed = Version(installed)
    except InvalidVersion:
        parsed = None
    if parsed is None or parsed.is_devrelease or parsed.local is not None:
        raise ProjectError(
            f"{DISTRIBUTION} {installed} is not a released version, so a project cannot pin it. "
            f"Run `agents init` from a release: `uvx --from {DISTRIBUTION} agents init`."
        )
    return installed


def pyproject_toml(name: str, sdk: str, *, exempt_from_exclude_newer: bool) -> str:
    lines = [
        "[project]",
        f'name = "{name}"',
        'version = "0.1.0"',
        f'requires-python = "{REQUIRES_PYTHON}"',
        f'dependencies = ["{DISTRIBUTION}[{",".join(EXTRAS)}]=={sdk}"]',
    ]
    uv: list[str] = []
    if Version(sdk).is_prerelease:
        uv += [
            "# A release candidate is a prerelease, so it is opt-in. Setting it here rather than passing",
            "# --prerelease=allow keeps `uv run` from re-resolving the lockfile on every command.",
            'prerelease = "allow"',
        ]
    if exempt_from_exclude_newer:
        exempt = ", ".join(f"{package} = false" for package in EXCLUDE_NEWER_EXEMPT)
        uv += [
            "# Your uv `exclude-newer` cutoff would hide a release published after it. Drop this line",
            f"# once the cutoff is past the day {DISTRIBUTION} {sdk} was released.",
            f"exclude-newer-package = {{ {exempt} }}",
        ]
    if uv:
        lines += ["", "[tool.uv]", *uv]
    return "\n".join(lines) + "\n"


def _template(template: str, **values: str) -> str:
    return Template(_TEMPLATES.joinpath(template).read_text(encoding="utf-8")).substitute(values)


def _key_source(install_host: str | None) -> str:
    if install_host is None:
        return "a key from Studio's [API keys](https://console.mistral.ai/api-keys)\npage"
    return f"an API key of `{install_host}`"


def main_py(name: str, model: str) -> str:
    return _template("main.py.tmpl", name=name, model=json.dumps(model))


def write(
    folder: Path, name: str, sdk: str, *, exempt_from_exclude_newer: bool, install_host: str | None = None
) -> list[str]:
    """Write the project's files in `folder`, which `check_folder` accepted, and return their names."""
    files = {
        "pyproject.toml": pyproject_toml(name, sdk, exempt_from_exclude_newer=exempt_from_exclude_newer),
        dockerfile.PYTHON_VERSION_FILE: f"{dockerfile.DEFAULT_PYTHON_VERSION}\n",
        "main.py": main_py(name, DEFAULT_MODEL),
        ".gitignore": _template("gitignore.tmpl"),
        "README.md": _template("README.md.tmpl", name=name, docs_url=DOCS_URL, key_source=_key_source(install_host)),
    }
    folder.mkdir(parents=True, exist_ok=True)
    for file_name, content in files.items():
        (folder / file_name).write_text(content, encoding="utf-8")
    dockerfile.write(folder / "Dockerfile")
    return [*files, "Dockerfile"]


def discard(folder: Path, *, created: bool) -> None:
    """Remove what `init` wrote in `folder`, which `check_folder` found empty, and the folder if `init` created it."""
    if created:
        shutil.rmtree(folder)
        return
    for child in folder.iterdir():
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()
