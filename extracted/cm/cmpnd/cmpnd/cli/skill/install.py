"""Plan, write, remove and report skill installs.

One install is one copy of the skill folder plus the symlinks that let other
agents find it. The copy holds a record, ``.cmpnd-skill.json``, with the
version that wrote it and a digest of every file it wrote. The record decides
ownership: a file whose digest matches belongs to the CLI, a file whose digest
differs is a user edit, and a file with no entry belongs to the user.

The writer plans every change before it touches the disk. It builds the new
copy in a temporary folder beside the target, carries the user's own files
into it, swaps it into place by rename, and then makes the links. A failure
puts back what it moved and removes what it made.
"""

from __future__ import annotations

import contextlib
import dataclasses
import datetime
import json
import os
import secrets
import shutil
import time
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any

from .. import credentials
from . import agents, bundle

SKILL_NAME = "cmpnd"
RECORD_NAME = ".cmpnd-skill.json"
RECORD_FORMAT = 1
REGISTRY_NAME = "skill-installs.json"

CURRENT = "current"
STALE = "stale"
NEWER = "newer"
EDITED = "edited"
MISSING = "missing"
LINKED = "linked"
UNOWNED = "unowned"


class SkillError(Exception):
    """A refusal or failure, with a message that says what to do."""


# --------------------------------------------------------------------------
# Records and the registry
# --------------------------------------------------------------------------


def read_record(folder: Path) -> dict[str, Any] | None:
    """The install record in a folder, or None when it has none or it is unreadable."""
    try:
        data = json.loads((folder / RECORD_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        return None
    return data


def registry_path() -> Path:
    return credentials.config_dir() / REGISTRY_NAME


def read_registry() -> list[Path]:
    try:
        data = json.loads(registry_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    installs = data.get("installs") if isinstance(data, dict) else None
    if not isinstance(installs, list):
        return []
    return [Path(p) for p in installs if isinstance(p, str)]


#: Seconds a registry lock may stand before another writer treats it as left by a
#: process that died, and seconds a writer waits for a held lock.
_LOCK_STALE_SECONDS = 30
_LOCK_WAIT_SECONDS = 10


@contextlib.contextmanager
def _registry_lock() -> Generator[None]:
    """Hold the registry for one read-and-write, so two installs never drop each other's entry."""
    lock = registry_path().with_suffix(".lock")
    lock.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    deadline = time.monotonic() + _LOCK_WAIT_SECONDS
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > _LOCK_STALE_SECONDS:
                    lock.unlink()
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() > deadline:
                raise SkillError(f"{_short(lock)} is held by another cmpnd skill command. Try again shortly.")
            time.sleep(0.1)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def _update_registry(change: Callable[[list[Path]], list[Path]]) -> None:
    with _registry_lock():
        path = registry_path()
        unique = sorted({str(p) for p in change(read_registry())})
        tmp = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
        tmp.write_text(json.dumps({"format": RECORD_FORMAT, "installs": unique}, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, path)


def _register(copy: Path) -> None:
    _update_registry(lambda paths: [*paths, copy])


def _unregister(copy: Path) -> None:
    _update_registry(lambda paths: [p for p in paths if p != copy])


# --------------------------------------------------------------------------
# Inspecting a folder on disk
# --------------------------------------------------------------------------


def _folder_files(folder: Path) -> tuple[dict[str, Path], list[str]]:
    """Regular files under a folder by relative POSIX path, and any symlinks inside it."""
    found: dict[str, Path] = {}
    links: list[str] = []
    for root, dirs, names in os.walk(folder, followlinks=False):
        base = Path(root)
        for name in list(dirs):
            if (base / name).is_symlink():
                links.append((base / name).relative_to(folder).as_posix())
                dirs.remove(name)
        for name in names:
            path = base / name
            rel = path.relative_to(folder).as_posix()
            if path.is_symlink():
                links.append(rel)
            elif rel != RECORD_NAME:
                found[rel] = path
    return found, links


@dataclasses.dataclass
class CopyState:
    """What an owned copy holds compared with its record."""

    record: dict[str, Any]
    edited: list[str]
    extras: list[str]
    inner_links: list[str]
    #: Recorded files that are gone. Nothing of the user's is lost by restoring them.
    missing: list[str] = dataclasses.field(default_factory=list)


def inspect_copy(folder: Path) -> CopyState | None:
    """Compare a copy with its record, or None when the folder has no record."""
    record = read_record(folder)
    if record is None:
        return None
    recorded: dict[str, str] = {k: v for k, v in record["files"].items() if isinstance(v, str)}
    present, inner_links = _folder_files(folder)
    edited = sorted(
        rel for rel, path in present.items() if rel in recorded and bundle.digest(path.read_bytes()) != recorded[rel]
    )
    extras = sorted(rel for rel in present if rel not in recorded)
    missing = sorted(rel for rel in recorded if rel not in present)
    return CopyState(record, edited, extras, sorted(inner_links), missing)


def _link_target(path: Path) -> Path:
    return (path.parent / os.readlink(path)).resolve()


def _short(path: Path) -> str:
    """A path for output, with the home folder written as ``~``."""
    try:
        return "~/" + path.relative_to(Path.home()).as_posix()
    except ValueError:
        return str(path)


# --------------------------------------------------------------------------
# Where an install goes
# --------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Scope:
    """The folder an install lives under, and how its paths resolve.

    ``kind`` is ``user`` (the home folder), ``project`` (the current folder)
    or ``dir`` (a plain copy in a folder the user names, with no links).
    """

    kind: str
    base: Path

    @property
    def copy_path(self) -> Path:
        if self.kind == "dir":
            return self.base / SKILL_NAME
        return self.base / agents.SHARED_SKILLS / SKILL_NAME

    def link_site(self, agent: agents.Agent) -> Path | None:
        """Where an agent needs a link, or None when it reads the shared folder."""
        if self.kind == "dir" or agent.reads_shared_folder(self.kind):
            return None
        folders = agent.skill_folders(self.kind)
        if not folders:
            raise SkillError(f"{agent.label()} has no {self.kind}-scope skills folder, so it cannot load the skill.")
        return self.base / folders[0] / SKILL_NAME


def scope_for(project: bool, directory: str | None) -> Scope:
    if directory is not None:
        return Scope("dir", Path(directory).expanduser().resolve())
    if project:
        return Scope(agents.PROJECT, Path.cwd().resolve())
    return Scope(agents.USER, Path.home())


# --------------------------------------------------------------------------
# Choosing agents
# --------------------------------------------------------------------------


@dataclasses.dataclass
class AgentChoice:
    targets: list[agents.Agent]
    unverified_found: list[agents.Agent]
    checked: list[Path]


def choose_agents(requested: list[str] | None) -> AgentChoice:
    """The agents to install for: the ones ``--agent`` names, or the verified ones detected."""
    if requested:
        chosen: list[agents.Agent] = []
        for agent_id in requested:
            agent = agents.by_id(agent_id)
            if agent is None:
                raise SkillError(
                    f"Unknown agent '{agent_id}'. Verified agents: {', '.join(agents.verified_ids())}. "
                    "`cmpnd skill install --help` explains where the full list comes from."
                )
            if agent not in chosen:
                chosen.append(agent)
        return AgentChoice(chosen, [], [])
    found = agents.detect(Path.home())
    if not found.verified:
        raise SkillError(
            "Found no coding agent in your home folder. Name one with --agent, for example "
            f"`cmpnd skill install --agent claude-code`. Verified agents: {', '.join(agents.verified_ids())}."
        )
    return AgentChoice(list(found.verified), list(found.unverified), list(found.checked))


# --------------------------------------------------------------------------
# The plan
# --------------------------------------------------------------------------


@dataclasses.dataclass
class LinkStep:
    agent_ids: list[str]
    site: Path
    #: What is at the site now: "absent", "link" (any symlink), or "copy" (an owned folder).
    current: str
    old_target: Path | None = None


@dataclasses.dataclass
class Plan:
    scope: Scope
    version: str
    files: dict[str, bytes]
    agents: list[agents.Agent]
    links: list[LinkStep]
    #: What is at the copy path now: "absent", "link", "copy" or "forced".
    current: str
    old_version: str | None = None
    old_target: Path | None = None
    carried: list[str] = dataclasses.field(default_factory=list)
    unchanged: bool = False
    force: bool = False
    unverified_found: list[agents.Agent] = dataclasses.field(default_factory=list)
    checked: list[Path] = dataclasses.field(default_factory=list)

    @property
    def copy_path(self) -> Path:
        return self.scope.copy_path


def _refuse_edits(path: Path, state: CopyState, force: bool) -> None:
    if state.inner_links and not force:
        raise SkillError(
            f"{_short(path)} holds symlinks the CLI did not write ({', '.join(state.inner_links)}). "
            "Remove them, or rerun with --force to replace the folder."
        )
    if state.edited and not force:
        raise SkillError(
            f"{_short(path)} has edited files: {', '.join(state.edited)}. "
            "Rerun with --force to replace them, or copy your edits somewhere safe first."
        )


def plan_install(
    scope: Scope,
    choice: AgentChoice,
    *,
    force: bool,
    files: dict[str, bytes] | None = None,
    version: str | None = None,
) -> Plan:
    files = bundle.files() if files is None else files
    version = bundle.cli_version() if version is None else version
    copy = scope.copy_path
    plan = Plan(
        scope=scope,
        version=version,
        files=files,
        agents=[],
        links=[],
        current="absent",
        force=force,
        unverified_found=choice.unverified_found,
        checked=choice.checked,
    )

    state: CopyState | None = None
    if copy.is_symlink():
        plan.current = "link"
        plan.old_target = _link_target(copy)
    elif copy.is_dir():
        state = inspect_copy(copy)
        if state is None:
            if not force:
                raise SkillError(
                    f"{_short(copy)} exists and the CLI did not write it. "
                    "Move it aside, or rerun with --force to replace it."
                )
            plan.current = "forced"
        else:
            _refuse_edits(copy, state, force)
            plan.current = "copy"
            plan.old_version = str(state.record.get("cli_version", "")) or None
            colliding = [rel for rel in state.extras if rel in files]
            if colliding and not force:
                raise SkillError(
                    f"{_short(copy)} has files of yours where the skill now ships its own: "
                    f"{', '.join(colliding)}. Rerun with --force to replace them."
                )
            plan.carried = [rel for rel in state.extras if rel not in files]
    elif copy.exists():
        if not force:
            raise SkillError(f"{_short(copy)} is a file, not a skill folder. Rerun with --force to replace it.")
        plan.current = "forced"

    # Keep the agents an earlier install served, so adding one never drops another.
    known: list[agents.Agent] = []
    if state is not None:
        for agent_id in state.record.get("agents", []):
            agent = agents.by_id(agent_id) if isinstance(agent_id, str) else None
            if agent is not None:
                known.append(agent)
    for agent in [*known, *choice.targets]:
        if agent not in plan.agents:
            plan.agents.append(agent)

    sites: dict[Path, list[str]] = {}
    for agent in plan.agents:
        site = scope.link_site(agent)
        if site is not None:
            sites.setdefault(site, []).append(agent.id)
    for site, ids in sites.items():
        step = LinkStep(agent_ids=ids, site=site, current="absent")
        if site.is_symlink():
            step.current = "link"
            step.old_target = _link_target(site)
        elif site.is_dir():
            site_state = inspect_copy(site)
            if site_state is None:
                if not force:
                    raise SkillError(
                        f"{_short(site)} exists and the CLI did not write it. "
                        "Move it aside, or rerun with --force to replace it with a link."
                    )
            else:
                _refuse_edits(site, site_state, force)
                # A copy at a link path (from a platform without symlinks) becomes a
                # link, so files the user added there have nowhere to go.
                if site_state.extras and not force:
                    raise SkillError(
                        f"{_short(site)} holds files the CLI did not write: {', '.join(site_state.extras)}. "
                        "Move them aside, or rerun with --force to replace the folder."
                    )
            step.current = "copy"
        elif site.exists():
            if not force:
                raise SkillError(f"{_short(site)} is a file, not a skill folder. Rerun with --force to replace it.")
            step.current = "copy"
        plan.links.append(step)

    if state is not None and not state.edited and not state.inner_links and not state.missing:
        same_files = state.record.get("files") == {rel: bundle.digest(data) for rel, data in files.items()}
        same_version = state.record.get("cli_version") == version
        same_agents = sorted(state.record.get("agents", [])) == sorted(a.id for a in plan.agents)
        links_ok = all(s.current == "link" and s.old_target == copy.resolve() for s in plan.links)
        plan.unchanged = same_files and same_version and same_agents and links_ok

    return plan


# --------------------------------------------------------------------------
# Writing
# --------------------------------------------------------------------------


def _now() -> str:
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_tree(folder: Path, files: dict[str, bytes]) -> None:
    folder.mkdir(mode=0o755)
    for rel, data in files.items():
        path = folder / rel
        path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        path.write_bytes(data)
        os.chmod(path, 0o644)


def _aside(path: Path) -> Path:
    return path.with_name(f".{path.name}.old-{secrets.token_hex(4)}")


def _remove(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def symlinks_supported() -> bool:
    """Whether this platform makes skill links. Windows needs extra rights for them."""
    return os.name != "nt"


def execute_install(plan: Plan, *, use_links: bool | None = None) -> None:
    use_links = symlinks_supported() if use_links is None else use_links
    copy = plan.copy_path
    copy.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    record = {
        "format": RECORD_FORMAT,
        "cli_version": plan.version,
        "installed_at": _now(),
        "agents": [a.id for a in plan.agents],
        "links": [str(s.site) for s in plan.links],
        "files": {rel: bundle.digest(data) for rel, data in plan.files.items()},
    }

    staged = copy.with_name(f".{copy.name}.tmp-{secrets.token_hex(4)}")
    # Old folders and links move aside by rename, so a failure can rename them back.
    moved: list[tuple[Path, Path]] = []  # (original, aside)
    made: list[Path] = []
    try:
        _write_tree(staged, plan.files)
        if plan.current == "copy":
            for rel in plan.carried:
                target = staged / rel
                target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
                shutil.copy2(copy / rel, target)
            # The user may have edited or added a file while the new copy was being built.
            state = inspect_copy(copy)
            changed = state is None or (state.edited and not plan.force)
            if state is not None and not changed:
                carried = [rel for rel in state.extras if rel not in plan.files]
                changed = carried != plan.carried or any(
                    (copy / rel).read_bytes() != (staged / rel).read_bytes() for rel in carried
                )
            if changed:
                raise SkillError(f"{_short(copy)} changed during the install. Nothing was changed; run it again.")
        (staged / RECORD_NAME).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        os.chmod(staged / RECORD_NAME, 0o644)

        if copy.is_symlink() or copy.exists():
            aside = _aside(copy)
            os.rename(copy, aside)
            moved.append((copy, aside))
        os.rename(staged, copy)
        made.append(copy)

        for step in plan.links:
            site = step.site
            site.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            if site.is_symlink() or site.exists():
                aside = _aside(site)
                os.rename(site, aside)
                moved.append((site, aside))
            if use_links:
                os.symlink(os.path.relpath(copy, site.parent), site, target_is_directory=True)
            else:
                shutil.copytree(copy, site)
            made.append(site)
        _register(copy)
    except BaseException:
        for path in reversed(made):
            _remove(path)
        for original, aside in reversed(moved):
            os.rename(aside, original)
        if staged.exists():
            shutil.rmtree(staged)
        raise
    for _original, aside in moved:
        _remove(aside)


# --------------------------------------------------------------------------
# Removing
# --------------------------------------------------------------------------


@dataclasses.dataclass
class Removal:
    copy: Path
    removed_links: list[Path]
    removed_copy: bool
    agents_left: list[str]


def uninstall(scope: Scope, agent_ids: list[str] | None, *, force: bool, dry_run: bool = False) -> Removal:
    copy = scope.copy_path
    if copy.is_symlink():
        raise SkillError(f"{_short(copy)} is a link the CLI did not make. Remove it yourself if you want it gone.")
    state = inspect_copy(copy) if copy.is_dir() else None
    if state is None:
        raise SkillError(f"No Cmpnd skill install at {_short(copy)}.")
    current_agents = [a for a in state.record.get("agents", []) if isinstance(a, str)]
    # A record can be committed to a project or edited by hand, so its links are
    # only claims. Uninstall touches a recorded path only when it is where this
    # scope puts one of the recorded agents' links.
    expected: set[Path] = set()
    for agent_id in current_agents:
        agent = agents.by_id(agent_id)
        site = scope.link_site(agent) if agent is not None else None
        if site is not None:
            expected.add(site)
    recorded_links = [Path(p) for p in state.record.get("links", []) if isinstance(p, str) and Path(p) in expected]

    def owned_site(site: Path) -> bool:
        """A link to this copy, or a copy the CLI wrote in place of a link where links are unavailable."""
        if site.is_symlink():
            return _link_target(site) == copy.resolve()
        site_state = inspect_copy(site) if site.is_dir() else None
        if site_state is None:
            return False
        held = sorted({*site_state.edited, *site_state.extras, *site_state.inner_links})
        if held and not force:
            raise SkillError(
                f"{_short(site)} holds files the CLI did not write or that you edited: {', '.join(held)}. "
                "Rerun with --force to remove them too."
            )
        return True

    if agent_ids:
        unknown = [a for a in agent_ids if a not in current_agents]
        if unknown:
            raise SkillError(f"The install at {_short(copy)} does not serve {', '.join(unknown)}.")
        remaining = [a for a in current_agents if a not in agent_ids]
        keep_sites = set()
        for agent_id in remaining:
            agent = agents.by_id(agent_id)
            site = scope.link_site(agent) if agent is not None else None
            if site is not None:
                keep_sites.add(site)
        drop = [s for s in recorded_links if s not in keep_sites and owned_site(s)]
        if not dry_run:
            for site in drop:
                _remove(site)
            record = dict(state.record)
            record["agents"] = remaining
            record["links"] = [str(s) for s in recorded_links if s in keep_sites]
            (copy / RECORD_NAME).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        return Removal(copy, drop, False, remaining)

    if (state.edited or state.extras or state.inner_links) and not force:
        held = sorted({*state.edited, *state.extras, *state.inner_links})
        raise SkillError(
            f"{_short(copy)} holds files the CLI did not write or that you edited: {', '.join(held)}. "
            "Rerun with --force to remove them too."
        )
    drop = [s for s in recorded_links if owned_site(s)]
    if not dry_run:
        for site in drop:
            _remove(site)
        shutil.rmtree(copy)
        _unregister(copy)
    return Removal(copy, drop, True, [])


# --------------------------------------------------------------------------
# Status
# --------------------------------------------------------------------------


@dataclasses.dataclass
class InstallStatus:
    path: Path
    state: str
    version: str | None = None
    agents: list[str] = dataclasses.field(default_factory=list)
    links: list[Path] = dataclasses.field(default_factory=list)
    edited: list[str] = dataclasses.field(default_factory=list)
    target: Path | None = None

    def as_json(self) -> dict[str, Any]:
        out: dict[str, Any] = {"path": str(self.path), "state": self.state}
        if self.version is not None:
            out["version"] = self.version
        if self.agents:
            out["agents"] = self.agents
        if self.links:
            out["links"] = [str(p) for p in self.links]
        if self.edited:
            out["edited"] = self.edited
        if self.target is not None:
            out["target"] = str(self.target)
        return out


def _copy_status(copy: Path, version: str, files: dict[str, bytes]) -> InstallStatus:
    state = inspect_copy(copy)
    if state is None:
        return InstallStatus(copy, UNOWNED)
    recorded_version = str(state.record.get("cli_version", ""))
    status = InstallStatus(
        copy,
        CURRENT,
        version=recorded_version or None,
        agents=[a for a in state.record.get("agents", []) if isinstance(a, str)],
        links=[Path(p) for p in state.record.get("links", []) if isinstance(p, str)],
        edited=[*state.edited, *(f"{rel} (missing)" for rel in state.missing)],
    )
    if status.edited:
        status.state = EDITED
    elif bundle.version_key(recorded_version) < bundle.version_key(version):
        status.state = STALE
    elif bundle.version_key(recorded_version) > bundle.version_key(version):
        status.state = NEWER
    elif state.record.get("files") != {rel: bundle.digest(data) for rel, data in files.items()}:
        # Same version, other files: a development build of this version.
        status.state = STALE
    return status


def _candidate_paths() -> list[Path]:
    """Folders where a skill named cmpnd may sit, at user scope and in the current folder."""
    paths: list[Path] = []
    for base, scope in ((Path.home(), agents.USER), (Path.cwd(), agents.PROJECT)):
        folders = {agents.SHARED_SKILLS}
        for agent in agents.all_agents():
            if agent.verified:
                folders.update(agent.skill_folders(scope))
        for folder in sorted(folders):
            paths.append(base / folder / SKILL_NAME)
    return paths


def status(*, version: str | None = None, files: dict[str, bytes] | None = None) -> list[InstallStatus]:
    version = bundle.cli_version() if version is None else version
    files = bundle.files() if files is None else files
    found: list[InstallStatus] = []
    seen: set[Path] = set()

    def add_copy(copy: Path) -> None:
        entry = _copy_status(copy, version, files)
        found.append(entry)
        # A copy written in place of a link, where links are unavailable, is its own
        # set of files an agent reads, so it gets its own line.
        for site in entry.links:
            if site not in seen and site.is_dir() and not site.is_symlink():
                seen.add(site)
                found.append(_copy_status(site, version, files))

    for copy in read_registry():
        if copy in seen:
            continue
        seen.add(copy)
        if copy.is_dir() and not copy.is_symlink():
            add_copy(copy)
        else:
            found.append(InstallStatus(copy, MISSING))

    for path in _candidate_paths():
        if path in seen:
            continue
        seen.add(path)
        if path.is_symlink():
            target = _link_target(path)
            record = read_record(target) if target.is_dir() else None
            if record is not None and str(path) in record.get("links", []):
                # A link this CLI made. Report its copy once, not the link.
                if target not in seen:
                    seen.add(target)
                    add_copy(target)
                continue
            found.append(InstallStatus(path, LINKED, target=target))
        elif path.is_dir():
            add_copy(path)
    return found


def failing(entries: list[InstallStatus]) -> bool:
    """Whether a script should treat the result as needing action."""
    return any(e.state in (STALE, EDITED) for e in entries)


def user_install_version() -> tuple[Path, str] | None:
    """The user-scope copy and the version that wrote it, read from its record alone."""
    copy = Scope(agents.USER, Path.home()).copy_path
    record = read_record(copy) if copy.is_dir() and not copy.is_symlink() else None
    if record is None:
        return None
    version = record.get("cli_version")
    return (copy, version) if isinstance(version, str) and version else None


def short(path: Path) -> str:
    return _short(path)
