"""find a commit a remote has (pushed base, commit on remote), recording the remote URL without credentials."""

from __future__ import annotations
import os
import re
import subprocess
import tempfile
from collections.abc import Callable
from functools import lru_cache

from ....generated.code_state import HELPER_PREFIX, has_misplaced_login


# A verify fetch pulls one commit at depth 1. Bounded for the same reason as
# ls-remote: an audit must not wedge on one unreachable remote.
_VERIFY_TIMEOUT = 20.0


_SHA_RE = re.compile(r"[0-9a-f]{40,64}")
#: A commit `commit_on_remote` may ask a remote for: a full or abbreviated SHA.
_COMMIT_RE = re.compile(r"[0-9a-fA-F]{7,64}")
_URI = re.compile(r"(?P<scheme>[A-Za-z][A-Za-z0-9+.-]*)://(?:(?P<login>[^/\s]*)@)?(?P<rest>.*)", re.S)
#: What an older client wrote in a login's place: no git command can reach the remote through it.
_REDACTED = "<redacted>"
#: ssh scp-syntax written by an older client: `<redacted>@host:path`.
_REDACTED_SCP = re.compile(r"<redacted>@(?=[^/\s]+:)")


def clean_remote(url: str | None) -> str | None:
    """A remote's URL as a run may record it: still fetchable, and with no login (agent feedback D80).

    Git remotes routinely carry tokens (GitHub Actions' ``https://x-access-token:<TOKEN>@github.com/...``), and a run's
    metadata is readable by the whole team. So an http(s) login goes whole, with any query (``persistent-https``,
    ``git+https`` too); elsewhere the user
    (``git@``, a helper's profile) is part of the address, never a secret, and stays, without a password. None when a
    password stands where git reads none: nobody can say which part is which."""
    if not url or has_misplaced_login(url):
        return None
    helper = HELPER_PREFIX.match(url)
    if helper is not None:  # `gcrypt::https://user:token@host/repo`
        inner = clean_remote(url[helper.end() :])
        return f"{helper.group()}{inner}" if inner else url
    match = _URI.fullmatch(url)
    if match is None:  # `git@host:path`, or a folder
        return url
    scheme, login, rest = match.group("scheme", "login", "rest")
    if scheme.lower().endswith(("http", "https")):
        return f"{scheme}://{rest.partition('?')[0]}"
    user = (login or "").partition(":")[0]
    return f"{scheme}://{user}@{rest}" if user else f"{scheme}://{rest}"


def resolve_remote(url: str | None, root: str, load_parent: Callable[[], str | None] = lambda: None) -> str | None:
    """`clean_remote`, and a remote written as a relative path (`../shared.git`) made one that means the same anywhere:
    the folder it names from ``root``, else, as git resolves a submodule's, against its parent repository's remote."""
    is_dotted = url is not None and url.startswith(("./", "../"))
    if not url or not (is_dotted or _is_folder_name(url)):
        return clean_remote(url)
    folder = os.path.normpath(os.path.join(root, url))
    if os.path.isdir(folder) or not is_dotted:
        return folder if os.path.isdir(folder) else url
    base = (load_parent() or "").rstrip("/")
    if not base or base.startswith(("./", "../")):
        return folder
    joint = "/"
    for part in url.rstrip("/").split("/"):
        if part == "..":
            cut = max(base.rfind("/"), base.rfind(":"))
            if cut <= 0 or base[:cut].endswith((":/", ":")):
                return folder  # more steps up than the parent's address has
            joint, base = ("/" if base[cut] == "/" else ":"), base[:cut]
        elif part != ".":
            base, joint = f"{base}{joint}{part}", "/"
    return base


def _is_folder_name(url: str) -> bool:
    """`shared.git`: no scheme, no `host:`, no leading `/`."""
    return _URI.fullmatch(url) is None and not url.startswith("/") and ":" not in url


def repair_remote(url: str | None) -> str | None:
    """A recorded remote as git can reach it: an older client's `<redacted>@` was an ssh user or an https login."""
    if not isinstance(url, str):
        return None
    if _REDACTED not in url:
        return clean_remote(url)
    if _URI.fullmatch(url) is None:
        return _REDACTED_SCP.sub("git@", url)
    is_ssh = url.lower().startswith(("ssh://", "git+ssh://", "ssh+git://"))
    return clean_remote(url.replace(f"{_REDACTED}@", "git@" if is_ssh else "", 1))


#: What a recorded remote may be before git fetches it: anybody who can write a run can set one, and git runs a program
#: for some addresses (`ext::`, `--upload-pack=`). https, ssh, and ssh's short form; no part starts with `-`, none has a
#: control character. A path is otherwise the host's business: git quotes it for ssh.
_HOST = r"(?:[A-Za-z0-9_][A-Za-z0-9._-]*|\[[0-9A-Fa-f:]+\])"
_USER = r"[A-Za-z0-9_][A-Za-z0-9._+~%-]*"
_PATH = r"[^\x00-\x1f\x7f-\x9f\u2028\u2029]+"
_WINDOWS_FOLDER = re.compile(r"[A-Za-z]:[\\/]")
_FETCHABLE = (
    re.compile(rf"(?:https://|ssh://(?:{_USER}@)?){_HOST}(?::[0-9]+)?/(?!-){_PATH}", re.I),
    re.compile(rf"(?!{_WINDOWS_FOLDER.pattern})(?:{_USER}@)?{_HOST}:(?![:-]|//){_PATH}"),
)
_FETCH_PROTOCOLS = "https:ssh"


def get_fetchable_remote(recorded: str | None) -> str | None:
    """The one check between a run's record and `git fetch`: the address as git may be given it (after `--`, with
    `build_fetch_env`), or None."""
    remote = repair_remote(recorded)
    if remote is None or has_misplaced_login(remote):
        return None
    return remote if any(pattern.fullmatch(remote) for pattern in _FETCHABLE) else None


def is_folder_address(remote: str) -> bool:
    """Whether git would read this address as a folder of its own machine: a path, `file://`, or no `host:` in front."""
    if remote.lower().startswith("file://") or _WINDOWS_FOLDER.match(remote):
        return True
    return _URI.fullmatch(remote) is None and ":" not in remote.partition("/")[0]


def is_commit_id(commit: object) -> bool:
    return isinstance(commit, str) and _COMMIT_RE.fullmatch(commit) is not None


def build_fetch_env(*, should_accept_new_host: bool = False) -> dict[str, str]:
    """git's environment for a recorded remote: a redirect or an `insteadOf` may not lead anywhere else either.
    ``should_accept_new_host``: a restore somebody asked for, on a machine that never spoke to the host."""
    env = {**_ls_remote_env(), "GIT_ALLOW_PROTOCOL": _FETCH_PROTOCOLS}
    if should_accept_new_host and "GIT_SSH_COMMAND" not in os.environ:
        env["GIT_SSH_COMMAND"] = f"{_SSH} -o StrictHostKeyChecking=accept-new"
    return env


def _remote_url(cwd: str, remote: str) -> str | None:
    return clean_remote(_git(cwd, "remote", "get-url", remote, check=False) or None)


def load_origin_url(cwd: str) -> str | None:
    """The remote a snapshot here would record (`origin`, else the first), credentials
    scrubbed; None outside a repo, with no remote, or with no git. Local: no network."""
    try:
        remotes = [r for r in _git(cwd, "remote", check=False).splitlines() if r.strip()]
        if not remotes:
            return None
        return _remote_url(cwd, "origin" if "origin" in remotes else remotes[0])
    except OSError:
        return None


#: Gives up by itself on a host that does not answer, so it never outlives the run by more than that.
_SSH = "ssh -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5"


def _ls_remote_env() -> dict:
    """Fail fast and write nothing: BatchMode refuses an unknown host key instead of
    `accept-new` adding it to known_hosts on a training box. A caller's own
    `GIT_SSH_COMMAND` still wins. Nobody is there to answer a prompt, so no program may open one: an empty
    `GIT_ASKPASS` beats the configured one."""
    return {
        # Nor does a program git starts (ssh, a login helper) get Probe's own keys.
        **{key: value for key, value in os.environ.items() if key != "SSH_ASKPASS" and not key.startswith("PROBE_")},
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_ASKPASS": "",
        "SSH_ASKPASS_REQUIRE": "never",
        "GCM_INTERACTIVE": "never",
        "GIT_SSH_COMMAND": os.environ.get("GIT_SSH_COMMAND", _SSH),
    }


@lru_cache(maxsize=256)
def commit_on_remote(remote: str, commit: str, timeout: float = _VERIFY_TIMEOUT) -> bool:
    """Can this commit actually be fetched from this remote, right now?

    The question a recorded reference is making a claim about, and the one nothing
    asked for 19 runs. `ls-remote` cannot answer it: it lists ref tips, while a
    capture base is usually an ancestor of one. So ask the server for the object
    itself -- a depth-1 fetch of the bare SHA into a throwaway repo, which is
    exactly what a reproduction would do.

    False means "could not prove it", not "definitely gone": an unreachable host,
    a timeout, or a private repo we lack credentials for all land here. That is
    the safe direction -- the alternative is calling a run reproducible on a guess.

    MEMOIZED on (remote, commit), which is what makes a bulk audit affordable.
    Runs from one machine share a base commit, so auditing 200 runs is a handful
    of fetches, not 200. This is never called during a run -- only by an explicit
    `check(verify=True)` -- so it cannot slow training or artifact upload.

    Both come from a run's recorded metadata, which any writer in the team can
    set: only an address `get_fetchable_remote` passes is asked about.
    """
    fetchable = get_fetchable_remote(remote)
    if fetchable is None or not is_commit_id(commit):
        return False
    with tempfile.TemporaryDirectory(prefix="probe-verify-") as tmp:
        _git(tmp, "init", "-q", ".", check=False, timeout=timeout)
        try:
            proc = subprocess.run(
                ["git", "fetch", "--depth", "1", "--quiet", "--", fetchable, commit],
                cwd=tmp, capture_output=True, text=True,
                # BatchMode, like `ls-remote`: an audit never adds a host key to known_hosts.
                env=build_fetch_env(), timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return False
        return proc.returncode == 0
from probe.sdk.capture.code.git import _git  # noqa: E402 -- pieces need each other; the front door loads this one first
