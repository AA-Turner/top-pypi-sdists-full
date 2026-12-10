"""`workspace_v2 clone`: copy one workspace's files and user items into a new or existing one.

The files travel through the caller's machine over the same SSH tunnels `pull` and `push` use, so
the two workspaces may sit on different clouds, providers or accounts: nothing on either side
reads the other's storage.
"""

import base64
from dataclasses import dataclass, field, replace
import os
import shlex
import shutil
import subprocess
import tempfile
import time
from typing import Any, Callable, Dict, List, Optional

from anyscale._private.sdk import _LAZY_SDK_SINGLETONS
import anyscale.workspace as workspace_api
from anyscale.workspace._private.workspace_sdk import PrivateWorkspaceSDK
from anyscale.workspace.commands import _WORKSPACE_SDK_SINGLETON_KEY
from anyscale.workspace.models import WorkspaceConfig, WorkspaceState


class CloneError(Exception):
    pass


class SshError(CloneError):
    """The connection failed or timed out, as opposed to a remote command failing.

    `permanent` is set when retrying cannot help, such as a refused key.
    """

    def __init__(self, message: str, *, permanent: bool = False) -> None:
        super().__init__(message)
        self.permanent = permanent


# ssh exits 255 for its own failures; a remote command's exit code passes through.
_SSH_FAILED = 255
_SSH_REFUSED = (b"Permission denied", b"Too many authentication failures")
# The shared SSH options set no connect or keepalive timeout, so each call here carries its own:
# a dropped network fails the clone instead of hanging it.
_PROBE_TIMEOUT_S = 30.0
_IO_TIMEOUT_S = 300.0
_INSTALL_TIMEOUT_S = 1800.0


def _ssh(
    workspace_id: str, command: str, *, direct_ssh: bool, timeout: float, **kwargs: Any
) -> "subprocess.CompletedProcess":
    try:
        result = workspace_api.run_command(
            id=workspace_id, command=command, direct_ssh=direct_ssh, timeout=timeout, **kwargs
        )
    except subprocess.TimeoutExpired as e:
        raise SshError(f"SSH to {workspace_id} timed out after {timeout:.0f}s") from e
    if result.returncode == _SSH_FAILED:
        stderr = getattr(result, "stderr", None) or b""
        detail = f": {stderr.decode(errors='replace').strip()}" if stderr else ""
        raise SshError(
            f"SSH to {workspace_id} failed{detail}",
            permanent=any(marker in stderr for marker in _SSH_REFUSED),
        )
    return result


@dataclass(frozen=True)
class SourceRef:
    id: Optional[str] = None  # noqa: A003
    name: Optional[str] = None
    cloud: Optional[str] = None
    project: Optional[str] = None


@dataclass(frozen=True)
class Destination:
    """Exactly one destination: a CR (with its submit callable), a config, or a workspace id."""

    # A RayCluster CR, and a callable that submits it and returns the new workspace's id.
    cr_spec: Optional[Dict[str, Any]] = None
    submit_cr: Optional[Callable[[Dict[str, Any]], str]] = None
    config: Optional[WorkspaceConfig] = None
    workspace_id: Optional[str] = None


@dataclass(frozen=True)
class CloneResult:
    source_id: str
    source_name: str
    destination_id: str
    destination_name: str
    created: bool
    # Set only when the caller chose the directory; a temporary one is removed.
    local_dir: Optional[str]
    # Items that were not copied; the working directory was.
    warnings: List[str] = field(default_factory=list)
    # Re-runs the whole clone into the same destination; safe to repeat.
    retry_command: Optional[str] = None


def _state(workspace_id: str) -> WorkspaceState:
    return WorkspaceState.validate(workspace_api.status(id=workspace_id))


def wait_until_running(
    workspace_id: str,
    *,
    timeout_s: float,
    interval_s: float,
    log: Callable[[str], None],
    sleep: Optional[Callable[[float], None]] = None,
    clock: Optional[Callable[[], float]] = None,
    stale_state: Optional[WorkspaceState] = None,
    started: bool = False,
) -> None:
    """`workspace.wait` polls to its timeout on ERRORED; this fails as soon as the start does.

    TERMINATED counts as failed only once STARTING was seen: right after a start request the
    workspace can still read TERMINATED. `stale_state`, the state a start was issued from, is
    likewise ignored until STARTING is seen. Pass `started` when no start was issued, so a stop
    is a failure from the first read.
    """
    # Looked up per call, not bound as defaults, so tests can patch the time module.
    sleep = sleep or time.sleep
    clock = clock or time.monotonic
    deadline = clock() + timeout_s
    last: Optional[WorkspaceState] = None
    while True:
        state = _state(workspace_id)
        if state != last:
            log(f"Workspace {workspace_id} is {state}.")
            last = state
        if state == WorkspaceState.RUNNING:
            return
        if state == stale_state and not started:
            pass
        elif state == WorkspaceState.ERRORED:
            raise CloneError(f"Workspace {workspace_id} failed to start ({state}).")
        if state in (WorkspaceState.STARTING, WorkspaceState.UPDATING):
            started = True
        elif started and state in (WorkspaceState.TERMINATED, WorkspaceState.TERMINATING):
            raise CloneError(f"Workspace {workspace_id} stopped while starting ({state}).")
        if clock() >= deadline:
            raise CloneError(
                f"Workspace {workspace_id} was not running after {timeout_s:.0f}s (last {state})."
            )
        sleep(interval_s)


def clone_workspace(  # noqa: PLR0913, PLR0912
    *,
    source: SourceRef,
    destination: Destination,
    local_dir: Optional[str],
    include_git_state: bool,
    start_source: bool,
    timeout_s: float,
    direct_ssh: bool,
    log: Callable[[str], None],
    interval_s: float = 10.0,
    include_editor_state: bool = False,
) -> CloneResult:
    """Nothing is created until the pull has finished, so a source failure creates nothing.

    Env vars, dependencies, dotfiles, histories and (optionally) editor settings are copied too.
    Each is independent: a failure becomes a warning on the result and the rest still run.

    The source is not left untouched: --start-source starts it (and leaves it running), and a pull
    with git state repacks its git repos.
    """
    src = workspace_api.get(
        id=source.id,
        name=source.name,
        cloud=source.cloud,
        project=source.project,
        include_config=False,
    )
    if destination.workspace_id == src.id:
        raise CloneError("The source and destination are the same workspace.")
    src_state = WorkspaceState.validate(src.state)
    if src_state != WorkspaceState.RUNNING and not start_source:
        raise CloneError(
            f"Source workspace '{src.name}' is {src_state}; its files can only be copied while "
            "it runs. Start it, or pass --start-source."
        )

    if src_state != WorkspaceState.RUNNING:
        log(f"Starting source workspace '{src.name}'.")
        workspace_api.start(id=src.id)
        wait_until_running(
            src.id, timeout_s=timeout_s, interval_s=interval_s, log=log, stale_state=src_state
        )

    dst_stale_state = None
    if destination.workspace_id is not None:
        # Before the pull, so an unstartable destination costs no download. Started now, its
        # startup overlaps the pull.
        dst_stale_state = _start_existing_destination(destination.workspace_id, log=log)

    warnings: List[str] = []
    # Before anything is created: an unreachable or refused source fails the clone here.
    _wait_for_ssh(src.id, direct_ssh=direct_ssh, interval_s=interval_s, log=log)
    items = _read_source_items(src.id, direct_ssh=direct_ssh, log=log, warnings=warnings)
    src_env = _parse_env(items.pop("env vars", None), lambda msg: _warn(msg, log, warnings))
    if destination.config is not None and src_env:
        merged = {**src_env, **(destination.config.env_vars or {})}
        destination = replace(destination, config=destination.config.options(env_vars=merged))
        log(f"Environment variables ({', '.join(sorted(src_env))}) are set on the new workspace.")

    def retry_command(dst_id: str) -> str:
        return _resume_command(
            src_id=src.id,
            dst_id=dst_id,
            include_git_state=include_git_state,
            include_editor_state=include_editor_state,
            direct_ssh=direct_ssh,
        )

    tmp_dir = None
    editor_dir = None
    if local_dir is None:
        tmp_dir = tempfile.mkdtemp(prefix="anyscale-clone-")
    work_dir = local_dir or tmp_dir
    assert work_dir is not None
    try:
        log(f"Copying the working directory of '{src.name}' to {work_dir}.")
        try:
            workspace_api.pull(
                id=src.id,
                local_dir=work_dir,
                pull_git_state=include_git_state,
                direct_ssh=direct_ssh,
            )
        except Exception as e:  # noqa: BLE001
            if local_dir is None:
                raise
            # The partial pull makes the directory non-empty, which a rerun refuses.
            raise CloneError(f"{e}\nEmpty {local_dir} before running clone again.") from e

        editor_archives: Dict[str, str] = {}
        if include_editor_state:
            editor_dir = tempfile.mkdtemp(prefix="anyscale-clone-editor-")
            editor_archives = _pull_editor_state(
                src.id,
                editor_dir=editor_dir,
                direct_ssh=direct_ssh,
                log=log,
                warnings=warnings,
            )

        dst_id = destination.workspace_id
        try:
            if dst_id is None:
                dst_id = _create_destination(destination, log=log)
                if destination.config is not None:
                    # create() leaves the workspace stopped; started here so a refused start
                    # still reports the new workspace's id.
                    workspace_api.start(id=dst_id)
            wait_until_running(
                dst_id,
                timeout_s=timeout_s,
                interval_s=interval_s,
                log=log,
                stale_state=dst_stale_state,
                started=destination.workspace_id is not None and dst_stale_state is None,
            )
            _warn_if_not_kuberay(dst_id, log)
            _wait_for_ssh(dst_id, direct_ssh=direct_ssh, interval_s=interval_s, log=log)
            log(f"Copying the working directory into workspace {dst_id}.")
            workspace_api.push(
                id=dst_id,
                local_dir=work_dir,
                push_git_state=include_git_state,
                direct_ssh=direct_ssh,
            )
        except (Exception, KeyboardInterrupt) as e:
            # A --to-id run through a temporary dir would resume with the command just run.
            if dst_id is None or (destination.workspace_id is not None and local_dir is None):
                raise
            # The destination exists now; say how to finish into it rather than make another.
            reason = str(e) or type(e).__name__
            message = (
                f"{reason}\nWorkspace {dst_id} exists. Once it is running, finish the copy "
                f"(safe to repeat) with:\n  {retry_command(dst_id)}"
            )
            if local_dir is not None:
                message += (
                    "\nTo resend only the files, without env vars, dependencies or settings:"
                    f"\n  {_push_command(dst_id=dst_id, local_dir=local_dir, include_git_state=include_git_state, direct_ssh=direct_ssh)}"
                )
            raise CloneError(
                f"{message}\nIf it cannot start, delete it with `anyscale workspace_v2 delete "
                f"--id {dst_id}` and run clone again."
            ) from e

        _push_items(
            src_id=src.id,
            dst_id=dst_id,
            items=items,
            src_env=src_env,
            write_env=destination.config is None,
            merge_dst_env=destination.workspace_id is not None,
            editor_archives=editor_archives,
            direct_ssh=direct_ssh,
            log=log,
            warnings=warnings,
        )

        dst = workspace_api.get(id=dst_id, include_config=False)
        return CloneResult(
            source_id=src.id,
            source_name=src.name,
            destination_id=dst_id,
            destination_name=dst.name,
            created=destination.workspace_id is None,
            local_dir=local_dir,
            warnings=warnings,
            retry_command=retry_command(dst_id) if warnings else None,
        )
    finally:
        if tmp_dir is not None:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        if editor_dir is not None:
            shutil.rmtree(editor_dir, ignore_errors=True)


_ABSENT = "ANYSCALE_CLONE_ABSENT"
# The list arrives on stdin into a file of its own, so concurrent or repeated clones never share
# one, and it is removed whatever pip does. The `pip` command, not `python -m pip`: only the
# command is wrapped to record installs for the workspace's next start. Being a script, it puts
# its own directory on sys.path, never the copied working directory.
_INSTALL_REQUIREMENTS = (
    'f="$(mktemp /tmp/anyscale-clone-requirements.XXXXXX)" && cat > "$f"; '  # noqa: S108
    'pip install -r "$f"; rc=$?; rm -f "$f"; exit $rc'
)
_EDITOR_DIRS = (".vscode-server", ".vscode-server-insiders", ".cursor-server")
_EDITOR_EXCLUDE = "./data/agent-host/sdk-cache"

# Remote shell path expressions tried in order; the first existing file wins. A variable that is
# unset or empty expands to a path that cannot exist.
_CLUSTER_STORAGE_CANDIDATES = (
    '"${ANYSCALE_CLUSTER_STORAGE_DIR:-/nonexistent}/.anyscale/FILE"',
    '"/mnt/cluster_storage/.anyscale/FILE"',
    '"$HOME/.anyscale/FILE"',
)
_SOURCE_ITEMS = {
    "env vars": [c.replace("FILE", ".env") for c in _CLUSTER_STORAGE_CANDIDATES],
    "dependencies": [c.replace("FILE", "requirements.txt") for c in _CLUSTER_STORAGE_CANDIDATES],
    ".workspacerc": ['"$HOME/.workspacerc"'],
    ".vimrc": ['"$HOME/.vimrc"'],
    ".tmux.conf": ['"$HOME/.tmux.conf"'],
    ".anyscaleignore": ['"$HOME/.anyscaleignore"'],
    "git config": [
        '"${GIT_CONFIG_GLOBAL:-/nonexistent}"',
        '"$HOME/.anyscale/gitconfig"',
        '"$HOME/.gitconfig"',
    ],
    "bash history": [
        '"${HISTFILE:-/nonexistent}"',
        '"$HOME/.anyscale/bash_history"',
        '"$HOME/.bash_history"',
    ],
    ".zsh_history": ['"$HOME/.zsh_history"'],
}  # type: Dict[str, List[str]]
# (env var holding the path, name under ~/.anyscale on a KubeRay workspace, name under $HOME)
_WRITE_TARGETS = {
    ".workspacerc": (None, None, ".workspacerc"),
    ".vimrc": (None, None, ".vimrc"),
    ".tmux.conf": (None, None, ".tmux.conf"),
    ".anyscaleignore": (None, None, ".anyscaleignore"),
    ".zsh_history": (None, None, ".zsh_history"),
    "git config": ("GIT_CONFIG_GLOBAL", "gitconfig", ".gitconfig"),
    "bash history": ("HISTFILE", "bash_history", ".bash_history"),
}


def _read_remote_file(
    workspace_id: str, candidates: List[str], *, direct_ssh: bool
) -> Optional[bytes]:
    """The first existing candidate's bytes, None if none exists. Raises on an SSH failure."""
    command = (
        f"for f in {' '.join(candidates)}; do "
        'if [ -f "$f" ]; then base64 -w0 "$f"; exit 0; fi; '
        f"done; echo {_ABSENT}"
    )
    result = _ssh(
        workspace_id, command, direct_ssh=direct_ssh, timeout=_IO_TIMEOUT_S, capture_output=True
    )
    if result.returncode != 0:
        raise CloneError(f"the read exited with {result.returncode}")
    out = (result.stdout or b"").strip()
    if not out or out == _ABSENT.encode():
        return None
    return base64.b64decode(out)


def _parse_env(raw: Optional[bytes], on_skipped: Callable[[str], None]) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for entry in (raw or b"").split(b"\0"):
        if entry:
            key, _, value = entry.decode(errors="replace").partition("=")
            # KubeRay writes the names unquoted into shell code, so only identifiers pass.
            if key.isascii() and key.isidentifier():
                env[key] = value
            else:
                on_skipped(f"env var {key!r}: not copied (the name is not a shell identifier)")
    return env


def _read_source_items(
    src_id: str, *, direct_ssh: bool, log: Callable[[str], None], warnings: List[str]
) -> Dict[str, bytes]:
    items: Dict[str, bytes] = {}
    for label, candidates in _SOURCE_ITEMS.items():
        try:
            data = _read_remote_file(src_id, candidates, direct_ssh=direct_ssh)
        except SshError:
            # Nothing is created yet, so stop rather than try the remaining items one by one.
            raise
        except Exception as e:  # noqa: BLE001
            _warn(f"{label}: could not read from the source ({e})", log, warnings)
            continue
        if data is None:
            log(f"{label}: not found on the source; skipping.")
        else:
            log(f"{label}: read from the source.")
            items[label] = data
    return items


def _warn(message: str, log: Callable[[str], None], warnings: List[str]) -> None:
    log(message)
    warnings.append(message)


def _write_remote(workspace_id: str, shell: str, data: bytes, *, direct_ssh: bool) -> None:
    result = _ssh(
        workspace_id,
        shell,
        direct_ssh=direct_ssh,
        timeout=_IO_TIMEOUT_S,
        input=data,
        capture_output=True,
    )
    if result.returncode != 0:
        raise CloneError(f"the write exited with {result.returncode}")


def _write_target_shell(var: Optional[str], kuberay_name: Optional[str], home_name: str) -> str:
    # Written to a sibling file and moved into place, so an interrupted run leaves the old file.
    # The path is resolved first: on KubeRay it can be a symlink, which a move would replace.
    shell = 't=""; '
    if var:
        shell += f't="${{{var}:-}}"; '
    if kuberay_name:
        shell += (
            'if [ -z "$t" ] && [ -d "$HOME/.anyscale/home" ]; then '
            f't="$HOME/.anyscale/{kuberay_name}"; fi; '
        )
    shell += (
        f'[ -n "$t" ] || t="$HOME/{home_name}"; mkdir -p "$(dirname "$t")" '
        '&& t="$(readlink -f "$t")" && tmp="$t.clone.$$" && cat > "$tmp" '
        '&& mv -f "$tmp" "$t" || { rm -f "$tmp"; exit 1; }'
    )
    return shell


def _default_dir_name(workspace_id: str, *, direct_ssh: bool) -> str:
    result = _ssh(
        workspace_id,
        'basename "$PWD"',
        direct_ssh=direct_ssh,
        timeout=_PROBE_TIMEOUT_S,
        capture_output=True,
    )
    name = (result.stdout or b"").decode().strip()
    if result.returncode != 0 or not name:
        raise CloneError("could not determine the workspace's default directory")
    return name


def _has_requirements(text: str) -> bool:
    return any(line.strip() and not line.strip().startswith("#") for line in text.splitlines())


def _push_items(  # noqa: PLR0913, C901
    *,
    src_id: str,
    dst_id: str,
    items: Dict[str, bytes],
    src_env: Dict[str, str],
    write_env: bool,
    merge_dst_env: bool,
    editor_archives: Dict[str, str],
    direct_ssh: bool,
    log: Callable[[str], None],
    warnings: List[str],
) -> None:
    lost_ssh: List[str] = []

    def step(label: str, fn: Callable[[], None], *, over_ssh: bool = True) -> None:
        # After one connection failure the rest would each wait out a timeout; report them now.
        if over_ssh and lost_ssh:
            _warn(f"{label}: not copied (SSH to {dst_id} failed earlier)", log, warnings)
            return
        try:
            fn()
        except SshError as e:
            lost_ssh.append(label)
            _warn(f"{label}: not copied ({e})", log, warnings)
        except Exception as e:  # noqa: BLE001
            _warn(f"{label}: not copied ({e})", log, warnings)

    if write_env and src_env:

        def copy_env() -> None:
            env = dict(src_env)
            if merge_dst_env:
                # The store the write replaces, not the pod's .env: the source's values win and
                # the destination's other variables stay, however many times this runs.
                stored = (
                    _env_var_client()
                    .get_workspace_proxied_dataplane_artifacts(dst_id)
                    .environment_variables
                    or []
                )
                env = {**dict(s.split("=", 1) for s in stored if "=" in s), **env}
            _env_var_client().update_workspace_env_vars_offline_only(
                workspace_id=dst_id, env_vars=env
            )
            log(
                f"env vars: wrote {', '.join(sorted(src_env))} to workspace {dst_id}; "
                "they take effect on its next start."
            )

        step("env vars", copy_env, over_ssh=False)

    requirements = items.get("dependencies")
    if requirements is not None:

        def copy_requirements() -> None:
            text = requirements.decode(errors="replace")
            if not _has_requirements(text):
                log("dependencies: the source list is empty; skipping.")
                return
            src_dir = _default_dir_name(src_id, direct_ssh=direct_ssh)
            dst_dir = _default_dir_name(dst_id, direct_ssh=direct_ssh)
            if src_dir != dst_dir:
                text = text.replace(f"/home/ray/{src_dir}/", f"/home/ray/{dst_dir}/")
            log(f"dependencies: installing into workspace {dst_id}.")
            result = _ssh(
                dst_id,
                _INSTALL_REQUIREMENTS,
                direct_ssh=direct_ssh,
                timeout=_INSTALL_TIMEOUT_S,
                input=text.encode(),
            )
            if result.returncode != 0:
                raise CloneError(
                    f"pip install exited with {result.returncode}; running the clone again "
                    "retries it"
                )

        step("dependencies", copy_requirements)

    for label, (var, kuberay_name, home_name) in _WRITE_TARGETS.items():
        data = items.get(label)
        if data is None:
            continue

        def copy_file(
            label=label, data=data, var=var, kuberay_name=kuberay_name, home_name=home_name
        ) -> None:
            log(f"{label}: copying to workspace {dst_id}.")
            _write_remote(
                dst_id,
                _write_target_shell(var, kuberay_name, home_name),
                data,
                direct_ssh=direct_ssh,
            )

        step(label, copy_file)

    for name, archive in editor_archives.items():

        def copy_editor(name=name, archive=archive) -> None:
            log(f"~/{name}: copying to workspace {dst_id}.")
            with open(archive, "rb") as f:
                result = _ssh(
                    dst_id,
                    f'mkdir -p "$HOME/{name}" && tar -C "$HOME/{name}/" -xzf -',
                    direct_ssh=direct_ssh,
                    timeout=_INSTALL_TIMEOUT_S,
                    stdin=f,
                    capture_output=True,
                )
            if result.returncode != 0:
                raise CloneError(f"tar exited with {result.returncode}")

        step(f"~/{name}", copy_editor)


def _pull_editor_state(
    src_id: str,
    *,
    editor_dir: str,
    direct_ssh: bool,
    log: Callable[[str], None],
    warnings: List[str],
) -> Dict[str, str]:
    archives: Dict[str, str] = {}
    for name in _EDITOR_DIRS:
        try:
            probe = _ssh(
                src_id,
                f'[ -d "$HOME/{name}" ] && echo present || echo {_ABSENT}',
                direct_ssh=direct_ssh,
                timeout=_PROBE_TIMEOUT_S,
                capture_output=True,
            )
            if probe.returncode != 0:
                raise CloneError(f"SSH exited with {probe.returncode}")
            if b"present" not in (probe.stdout or b""):
                log(f"~/{name}: not found on the source; skipping.")
                continue
            log(f"~/{name}: reading from the source.")
            path = os.path.join(editor_dir, name)
            with open(path, "wb") as f:
                result = _ssh(
                    src_id,
                    f"tar -C \"$HOME/{name}/\" -czf - --exclude='{_EDITOR_EXCLUDE}' .",
                    direct_ssh=direct_ssh,
                    timeout=_INSTALL_TIMEOUT_S,
                    stdout=f,
                )
            if result.returncode != 0:
                raise CloneError(f"tar exited with {result.returncode}")
            archives[name] = path
        except SshError:
            raise
        except Exception as e:  # noqa: BLE001
            _warn(f"~/{name}: could not read from the source ({e})", log, warnings)
    return archives


def _env_var_client() -> Any:
    # The env-var write has no public API; the workspace SDK's client is the only way to it.
    if _WORKSPACE_SDK_SINGLETON_KEY not in _LAZY_SDK_SINGLETONS:
        _LAZY_SDK_SINGLETONS[_WORKSPACE_SDK_SINGLETON_KEY] = PrivateWorkspaceSDK()
    return _LAZY_SDK_SINGLETONS[_WORKSPACE_SDK_SINGLETON_KEY].client


def _warn_if_not_kuberay(workspace_id: str, log: Callable[[str], None]) -> None:
    """The user items are written for KubeRay destinations; other stacks are untested."""
    try:
        is_kuberay = bool(_env_var_client().get_workspace(id=workspace_id).kuberay_cr_id)
    except Exception:  # noqa: BLE001
        return  # A failed lookup must not fail the clone.
    if not is_kuberay:
        log(
            f"Warning: workspace {workspace_id} is not a KubeRay workspace. Env vars, "
            "dependencies and settings are copied, but only KubeRay destinations are tested."
        )


# RUNNING means the cluster is ready; on KubeRay sshd starts from a backgrounded postStart hook
# that pod readiness does not wait for.
_SSH_READY_TIMEOUT_S = 300.0


def _wait_for_ssh(
    workspace_id: str, *, direct_ssh: bool, interval_s: float, log: Callable[[str], None]
) -> None:
    deadline = time.monotonic() + _SSH_READY_TIMEOUT_S
    while True:
        try:
            result = _ssh(
                workspace_id,
                "true",
                direct_ssh=direct_ssh,
                timeout=_PROBE_TIMEOUT_S,
                capture_output=True,
            )
            if result.returncode == 0:
                return
            last = f"exit {result.returncode}"
        except SshError as e:
            # A refused key does not heal by waiting.
            if e.permanent:
                raise CloneError(f"{e}. Check that you can SSH into {workspace_id}.") from e
            last = str(e)
        if time.monotonic() >= deadline:
            raise CloneError(
                f"Workspace {workspace_id} is running but did not accept SSH within "
                f"{_SSH_READY_TIMEOUT_S:.0f}s (last {last})."
            )
        log(f"Workspace {workspace_id} is not accepting SSH yet; retrying.")
        time.sleep(interval_s)


def _resume_command(
    *,
    src_id: str,
    dst_id: str,
    include_git_state: bool,
    include_editor_state: bool,
    direct_ssh: bool,
) -> str:
    """The whole clone again, into the destination; every step is safe to repeat."""
    args = ["anyscale", "workspace_v2", "clone", "--id", src_id, "--to-id", dst_id]
    if not include_git_state:
        args.append("--no-git-state")
    if include_editor_state:
        args.append("--include-editor-state")
    if direct_ssh:
        args.append("--direct-ssh")
    return " ".join(shlex.quote(a) for a in args)


def _push_command(
    *, dst_id: str, local_dir: str, include_git_state: bool, direct_ssh: bool
) -> str:
    args = ["anyscale", "workspace_v2", "push", "--id", dst_id, "--local-dir", local_dir]
    if include_git_state:
        args.append("--push-git-state")
    if direct_ssh:
        args.append("--direct-ssh")
    return " ".join(shlex.quote(a) for a in args)


def _create_destination(destination: Destination, *, log: Callable[[str], None]) -> str:
    if destination.cr_spec is not None:
        assert destination.submit_cr is not None
        dst_id = destination.submit_cr(destination.cr_spec)
        log(f"Submitted workspace {dst_id}; it starts once the scheduler admits it.")
        return dst_id
    assert destination.config is not None
    dst_id = workspace_api.create(destination.config)
    log(f"Created workspace {dst_id}.")
    return dst_id


def _start_existing_destination(
    workspace_id: str, *, log: Callable[[str], None]
) -> Optional[WorkspaceState]:
    """Returns the state a start was issued from, None if it was already up or starting."""
    state = _state(workspace_id)
    if state == WorkspaceState.TERMINATING:
        raise CloneError(
            f"Workspace {workspace_id} is stopping; wait until it has stopped, then run clone again."
        )
    if state in (WorkspaceState.TERMINATED, WorkspaceState.ERRORED):
        workspace_api.start(id=workspace_id)
        log(f"Starting workspace {workspace_id}.")
        return state
    return None


def local_dir_problem(local_dir: str) -> Optional[str]:
    """A pull into a non-empty directory would push its unrelated files too."""
    if not os.path.exists(local_dir):
        return None
    if not os.path.isdir(local_dir):
        return f"--local-dir '{local_dir}' is not a directory."
    if os.listdir(local_dir):
        return f"--local-dir '{local_dir}' must be empty or not exist."
    return None


WORKSPACE_ANNOTATION = "anyscale.com/workspace"


def cr_problem(spec: Any, name: Optional[str] = None) -> Optional[str]:
    """The backend's cheap workspace-CR checks, so a bad file fails before the pull.

    The name's DNS-1035 rule, the namespace, and whether the name is taken stay server-side.
    """
    if not isinstance(spec, dict):
        return "The CR file must hold a single KubeRay CR (a YAML mapping)."
    if spec.get("kind") != "RayCluster":
        return f"A workspace CR must be a RayCluster, not {spec.get('kind')!r}."
    metadata = spec.get("metadata")
    annotations = metadata.get("annotations") if isinstance(metadata, dict) else None
    if not isinstance(annotations, dict) or annotations.get(WORKSPACE_ANNOTATION) != "true":
        return f'A workspace CR must set the annotation {WORKSPACE_ANNOTATION}: "true".'
    if not name and not (isinstance(metadata, dict) and metadata.get("name")):
        return "The CR needs a name: set metadata.name or pass --to-name."
    return None
