"""SDK credential + endpoint resolution.

Precedence (highest first): explicit argument -> environment -> config file.

Env vars:
  PROBE_BASE_URL      e.g. https://api.prbe.ai
  PROBE_CA_BUNDLE     your own server's CA (a PEM file's path), trusted for that server alone, added to the
                      public ones (`foundation/tls/server_ca.py`); saved at sign-in as `ca_bundle`
  PROBE_TOKEN         a user API token (probe_pat_...) for /v1
  PROBE_RUN_TOKEN     a run's own token (probe_run_..., forwarded over ssh): used only when
                      PROBE_TOKEN is unset, and only if it is a per-run token
  PROBE_MCP_TOKEN     a read-only token for the MCP surface (see mcp_token below)
  PROBE_MCP_URL       the Probe MCP to read from (default: the stock MCP, only beside
                      the stock API; see mcp_url)
  PROBE_SERVICE_TOKEN a team API key (probe_svc_...): read-only, reads as the admin who made
                      it; outranks a login in the config file, and refuses to sit beside PROBE_TOKEN
  PROBE_INGEST_TOKEN  an ingest token (ros_ing_...) for /ingest
  PROBE_KEY_LIMIT     `daemon` or `read`: the `X-Probe-Key-Limit` every request of this process
                      sends (the daemon's jailed CLI runs with `daemon`; `machine_key.py`)
  PROBE_HMAC_SECRET   optional shared secret for the X-Signature body HMAC on /ingest
  PROBE_WORKSPACE     this computer's workspace (an id or a slug), overriding the context file
  PROBE_WORKSPACE_LIMIT  limit this process's reads to one workspace (an id or a slug), or
                      `team` for none, overriding the context's limit (`workspace_limit.py`)
  PROBE_WORKSPACE_LIMIT_TEAM_ITEMS  `show` (default) or `hide` team-wide items under that limit
  PROBE_PROJECT       the active project id/slug, overriding the context file
  PROBE_HEARTBEAT_SECONDS  run auto-heartbeat interval (default 60; <=0 disables —
                      see Run.start_heartbeat; env only, not read from this file)
  PROBE_MODE          what probe.init() does: `online` (default), `disabled` (a
                      no-op run, no network, no files; see sdk/run/disabled.py) or
                      `offline` (record with no network, `probe sync` later;
                      see sdk/delivery/offline/offline.py)
  PROBE_INIT_FALLBACK `offline`: when an online probe.init() runs out of its
                      budget, record offline (`probe sync`) instead of opening
                      the run deferred in the outbox (T9.8)
  PROBE_INIT_TIMEOUT_SEC  how long probe.init() retries an unreachable or failing
                      API before it opens the run deferred, created by the outbox
                      once Probe answers (default 90; 0 = a few quick retries only)

Config file: $XDG_CONFIG_HOME/probe/config.json (default ~/.config/probe/config.json),
written by the Probe wizard's sign-in (``npx -y probe-research@latest``), which captures the token
via the browser handoff; ``probe wizard --action login --token`` is the air-gap-friendly
paste path.

``token`` is the machine key once the context marks it so (``token_kind``/``token_sha256``,
`machine_key.py`): one key for the CLI, the daemon (`X-Probe-Key-Limit: daemon`) and the MCP
server (``read``). ``mcp_token``, ``companion_token`` and ``ingest_token`` are LEGACY per-purpose
keys, read only where no machine key exists. ``mcp_token`` is a ``scopes:['read']`` token handed
to an MCP client; nothing falls back from it to a plain ``token`` (writable).

Shape (v2)
----------
Named contexts, kubectl-style: one machine, several endpoints or tenants::

    {
      "version": 2,
      "current_context": "default",
      "contexts": {
        "default": {
          "base_url": "...", "token": "...", "mcp_token": "...",
          "ca_bundle": {"certificates": "<PEM>", "base_url": "<the server they are for>"},
          "workspace": {"id": "<uuid>", "project": "<uuid-or-slug>",
                        "limit": true, "team_items": "show", "name": "...", "slug": "..."}
        }
      }
    }

``limit`` / ``team_items`` / ``name`` / ``slug`` are this computer's WORKSPACE LIMIT
(`probe workspace limit`, `probe.sdk.settings.workspace_limit`): when ``limit`` is true
every request names ``id`` and the API narrows reads to it. Absent or false is the whole
team; ``id`` is the filing pin either way.

**The active project nests *inside* ``workspace``**, so "a project from workspace A while
B is active" is unrepresentable: ``workspace use`` replaces the whole object. Two
workspace+project pairs at once is what a second *context* is for.

v1 (a flat ``{base_url, token, ...}``) is migrated **in memory on read**, never written
back (the config may be symlinked into a dotfiles repo; ``save_file`` resolves symlinks
too). It becomes v2 on the next genuine save.
"""

from __future__ import annotations

import functools
import json
import os
import stat
import tempfile
import time
from collections.abc import Iterable, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable
from probe.foundation.compat.compat import StrEnum
from pathlib import Path

from ...foundation.durable import homedir
from ...foundation.key_limit import LIMIT_ENV as KEY_LIMIT_ENV
from ...foundation.machine_slot import (
    MACHINES_KEY,
    SLOT_FIELDS,
    TOKEN_DEVICE_KEY,
    SignInPlace,
    choose_sign_in_place,
    drop_moved_mcp_token,
    get_slot,
    is_machine_marked,
    is_shared_home,
    pick_machine_credentials,
    remove_sign_in,
    update_context,
    write_sign_in,
)
from ...foundation.tls.server_ca import note_asked_server, note_named_host
from .ca_bundle import fit_ca_bundle
from .credential_choice import choose_api_credential, rank_of
from .key_home import drop_refused_keys, get_saved_server, is_key_move, leave_keys_behind
from .key_home import keep_stored_keys_home as keep_stored_keys_home  # callers read it here
from .read_only_seat import get_seat_mode
from .workspace_limit import LIMIT_ENV

if TYPE_CHECKING:
    from .workspace_limit import WorkspaceLimit

DEFAULT_BASE_URL = "https://api.prbe.ai"
#: The hosted Probe MCP that serves the stock API's tenants.
STOCK_MCP_URL = "https://mcp.prbe.ai/mcp"

# Repository configs are preferences, so they are size-bounded: a repo symlink to a device or
# a giant file must not exhaust a hook/CLI process. Machine configs stay unbounded (compat).
FOLDER_CONFIG_MAX_BYTES = 64 * 1024

CONFIG_VERSION = 2
DEFAULT_CONTEXT = "default"

# Environment variables the settings read.
BASE_URL_ENV = "PROBE_BASE_URL"
TOKEN_ENV = "PROBE_TOKEN"
#: A run's own token as ssh forwards it (`compute_connect` SendEnv): read only when PROBE_TOKEN is unset, and only
#: a per-run token, so a forwarded value never acts as a full credential (`read_env_token`).
RUN_TOKEN_ENV = "PROBE_RUN_TOKEN"
SERVICE_TOKEN_ENV = "PROBE_SERVICE_TOKEN"
#: A team API key's prefix: read-only and team-scoped, whichever field or variable carries it.
TEAM_KEY_PREFIX = "probe_svc_"
MCP_TOKEN_ENV = "PROBE_MCP_TOKEN"
MCP_URL_ENV = "PROBE_MCP_URL"
INGEST_TOKEN_ENV = "PROBE_INGEST_TOKEN"
HMAC_SECRET_ENV = "PROBE_HMAC_SECRET"
WORKSPACE_ENV = "PROBE_WORKSPACE"
PROJECT_ENV = "PROBE_PROJECT"
RUN_ID_ENV = "PROBE_RUN_ID"
#: The launch that started this process (a Ray launcher sets it in its workers' env): their leases carry it,
#: so the launcher releases exactly its own workers' leases when its job ends (`_rl_owner.release_worker_leases`).
LAUNCH_ID_ENV = "PROBE_LAUNCH_ID"
CONFIG_PATH_ENV = "PROBE_CONFIG_PATH"
#: The name the daemon's jailed CLI's settings copy's folder starts with (`jail_policy`, `tempfile.mkdtemp`).
CONFIG_COPY_PREFIX = "probe-cli-config-"
XDG_CONFIG_HOME_ENV = "XDG_CONFIG_HOME"

# Config-file keys: per-context credentials, then the file's top-level keys.
BASE_URL_KEY = "base_url"
TOKEN_KEY = "token"
MCP_TOKEN_KEY = "mcp_token"
SERVICE_TOKEN_KEY = "service_token"
INGEST_TOKEN_KEY = "ingest_token"
HMAC_SECRET_KEY = "hmac_secret"
WORKSPACE_KEY = "workspace"
PROJECT_KEY = "project"
ID_KEY = "id"
VERSION_KEY = "version"
CURRENT_CONTEXT_KEY = "current_context"
CONTEXTS_KEY = "contexts"
DEFAULTS_KEY = "defaults"

# Per-context credential/endpoint keys: migrate v1 and decide what a top-level strip removes.
_CONTEXT_KEYS = (
    BASE_URL_KEY,
    TOKEN_KEY,
    MCP_TOKEN_KEY,
    SERVICE_TOKEN_KEY,
    INGEST_TOKEN_KEY,
    HMAC_SECRET_KEY,
    WORKSPACE_KEY,
)

#: Context key, LEGACY: the old one-time handover and the old `probe workspace use --clear`
#: both wrote it. Nothing writes it now; with no pin it still reads as cleared.
WORKSPACE_HANDOVER = "workspace_handover"

#: Context key: the person ran `probe workspace use --clear`, so nothing re-pins their
#: home workspace on this computer (`Client._pin_home_workspace`, the setup wizard).
WORKSPACE_CLEARED = "workspace_cleared"


def is_workspace_cleared(context: dict) -> bool:
    """Whether this computer's workspace was cleared on purpose (the new key or the legacy one).

    Only means something while the context has no pin: a later pick wins over a clear."""
    return bool(context.get(WORKSPACE_CLEARED) or context.get(WORKSPACE_HANDOVER))


#: Context updates that end an earlier clear: merged into every pin pick or loss that is
#: not `probe workspace use --clear`, so a stale flag never refuses a later create.
WORKSPACE_CLEAR_RESET = {WORKSPACE_CLEARED: None, WORKSPACE_HANDOVER: None}


class WorkspaceSource(StrEnum):
    """Where `Settings.workspace` came from (`resolve`): only a PIN is this computer's to drop."""

    EXPLICIT = "explicit"  # resolve(workspace=...)
    ENV = "env"  # PROBE_WORKSPACE
    LIMIT = "limit"  # PROBE_WORKSPACE_LIMIT, filing where it can see
    PIN = "pin"  # the context's saved pin (`probe workspace use`, the setup wizard)


class ProjectSource(StrEnum):
    """Where `Settings.project` came from (`resolve`): a run opens in this session's
    project ahead of a CONTEXT one, never ahead of the other two (`runs/home.py`)."""

    EXPLICIT = "explicit"  # resolve(project=...)
    ENV = "env"  # PROBE_PROJECT
    CONTEXT = "context"  # the context's saved project (`probe project use`)


#: Config path for the daemon's shell: never exists, so its `probe` has no key (`probe.daemon.shell.runner.minimal_env`).
DAEMON_SHELL_CONFIG = "/nonexistent/probe-daemon-shell/config.json"

#: A per-run token (app/auth/run_tokens.py) records ONE run; the prefix names the kind, the server verifies.
RUN_TOKEN_PREFIX = "probe_run_"


@functools.lru_cache(maxsize=16)
def run_token_run_id(token: str | None) -> str | None:
    """The run a per-run token records (its `rid` claim), else None. Read WITHOUT verifying:
    this only routes the attach; the server checks signature, run and expiry per request.
    Cached: every send asks it (`Transport.request`), and it depends on the string alone."""
    if not token or not token.startswith(RUN_TOKEN_PREFIX):
        return None
    import base64

    try:
        payload = token[len(RUN_TOKEN_PREFIX):].split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (IndexError, ValueError, UnicodeDecodeError):
        return None
    rid = claims.get("rid") if isinstance(claims, dict) else None
    return rid if isinstance(rid, str) and rid else None


def read_env_token(env: Mapping[str, str]) -> str | None:
    """PROBE_TOKEN when it is set (empty: None), else PROBE_RUN_TOKEN when it is a whole per-run token for this
    process's run (PROBE_RUN_ID, when set): any other value there, a stale one or a cut one, is ignored. Both
    without surrounding whitespace: a Secret made with `--from-file` keeps the file's newline."""
    if TOKEN_ENV in env:
        return env[TOKEN_ENV].strip() or None
    run_token = (env.get(RUN_TOKEN_ENV) or "").strip()
    rid = run_token_run_id(run_token) if run_token.count(".") == 2 else None
    wanted = (env.get(RUN_ID_ENV) or "").strip()
    return run_token if rid and (not wanted or rid == wanted) else None


def env_run_id() -> str:
    """The run this process must join: PROBE_RUN_ID, else the one the env's per-run token records ("" for neither)."""
    return os.environ.get(RUN_ID_ENV, "").strip() or (run_token_run_id(read_env_token(os.environ)) or "")


def read_launch_id() -> str | None:
    """PROBE_LAUNCH_ID when it is a UUID (the launch that started this process), else None."""
    import uuid

    raw = os.environ.get(LAUNCH_ID_ENV, "").strip()
    try:
        return str(uuid.UUID(raw)) if raw else None
    except ValueError:
        return None


def mcp_url(base_url: str) -> str | None:
    """The MCP for a credential belonging to `base_url`: `PROBE_MCP_URL`, else the hosted MCP
    paired with that hosted API name (`hosted.get_hosted_mcp_url`), else the one its own server named
    (`deployment.load_deployment`, no request), else none (a key must never go to a deployment that
    did not mint it). Used by the daemon's reader and `probe mcp tools|call`."""
    explicit = os.environ.get(MCP_URL_ENV)
    if explicit:
        note_named_host(explicit, base_url)
        return explicit
    from .hosted import get_hosted_mcp_url

    hosted = get_hosted_mcp_url(base_url)
    if hosted is not None:
        return hosted
    from .deployment import load_deployment

    learned = load_deployment(base_url)
    if learned is None or learned.mcp_url is None:
        return None
    note_named_host(learned.mcp_url, base_url)  # its own CA signed both
    return learned.mcp_url


def config_path() -> Path:
    """`PROBE_CONFIG_PATH`, then `XDG_CONFIG_HOME`, then `~/.config`.

    The override must be honoured HERE because `version_policy`, `capabilities`,
    `_telemetry_core` and `sdk.session_marker` honour it: when only this writer ignored
    it, values landed in `~/.config` while readers looked elsewhere, so settings
    vanished under any test/dev environment that set it.
    """
    override = os.environ.get(CONFIG_PATH_ENV)
    if override:
        return Path(override)
    return get_default_config_path()


def get_default_config_path() -> Path:
    """Where the config lives with no `PROBE_CONFIG_PATH`: `XDG_CONFIG_HOME`, then `~/.config`."""
    base = os.environ.get(XDG_CONFIG_HOME_ENV)
    root = Path(base) if base else homedir.home() / ".config"
    return root / "probe" / "config.json"


def _migrate(data: dict) -> dict:
    """Return ``data`` in v2 shape. Pure — never touches disk."""
    if not data:
        return {}
    if isinstance(data.get(CONTEXTS_KEY), dict):
        data.setdefault(VERSION_KEY, CONFIG_VERSION)
        data.setdefault(CURRENT_CONTEXT_KEY, DEFAULT_CONTEXT)
        return data
    # v1: a flat credential blob; all of it is one context. Unknown keys are carried across
    # too (likelier a newer client's than junk; dropping credentials on read is unrecoverable).
    #
    # EXCEPT `defaults`, hoisted to the top level: it mirrors session_marker.DEFAULTS_KEY and
    # is machine-wide BY CONTRACT. CLIs through 0.95.1 wrote it raw into v1 files; wrapping it
    # in the context would bury it where `default_tracking` never looks and turn an explicit
    # "off" into "on" at the next write.
    flat = dict(data)
    defaults = flat.pop(DEFAULTS_KEY, None)
    migrated = {
        VERSION_KEY: CONFIG_VERSION,
        CURRENT_CONTEXT_KEY: DEFAULT_CONTEXT,
        CONTEXTS_KEY: {DEFAULT_CONTEXT: flat},
    }
    if isinstance(defaults, dict):
        migrated[DEFAULTS_KEY] = defaults
    elif defaults is not None:
        # Not ours if it is not a dict — leave it where it was found.
        flat[DEFAULTS_KEY] = defaults
    return migrated


class ConfigUnreadable(Exception):
    """The config file exists but could not be parsed.

    Distinct from "no config yet": identical to a reader, never to a WRITER. See :func:`load_file`.
    """


def _read_config_text(
    path: Path,
    *,
    require_regular: bool = False,
    max_bytes: int | None = None,
) -> str:
    """Read one config; folder configs pass ``require_regular=True`` and a byte limit
    (``O_NONBLOCK`` fails fast on a FIFO/device; ``fstat`` validates the fd that is read;
    symlinks to regular files work). Machine configs keep plain ``Path.read_text``.
    """
    if not require_regular:
        return path.read_text(encoding="utf-8")

    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"{path} is not a regular file")
        if max_bytes is not None and info.st_size > max_bytes:
            raise ValueError(f"{path} exceeds the {max_bytes}-byte size limit")
        chunks: list[bytes] = []
        remaining = None if max_bytes is None else max_bytes + 1
        while remaining is None or remaining:
            chunk = os.read(fd, 16 * 1024 if remaining is None else min(16 * 1024, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            if remaining is not None:
                remaining -= len(chunk)
        raw = b"".join(chunks)
        if max_bytes is not None and len(raw) > max_bytes:
            raise ValueError(f"{path} exceeds the {max_bytes}-byte size limit")
        return raw.decode("utf-8")
    finally:
        os.close(fd)


def _load_json_file(
    path: Path,
    *,
    strict: bool = False,
    migrate: bool = False,
    require_regular: bool = False,
    max_bytes: int | None = None,
    should_raise_os_errors: bool = False,
) -> dict:
    """Read one JSON-object config, optionally migrating the machine shape. ``should_raise_os_errors``: a read that
    failed (not a missing file) raises its `OSError` (`load_file`'s bounded read tells it from an empty config).

    Readers get ``{}`` for an unreadable file too (``mcp/server/server.py`` calls ``.get()``
    unguarded). Writers must pass ``strict=True``: a corrupt file read as empty would
    REPLACE every stored context, so one truncated byte would drop every token on the
    machine and exit 0.
    """
    try:
        data = json.loads(_read_config_text(path, require_regular=require_regular, max_bytes=max_bytes))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:  # a JSON error is a ValueError
        if should_raise_os_errors and isinstance(exc, OSError) and not strict:
            raise
        if strict:
            raise ConfigUnreadable(
                f"{path} exists but could not be read ({exc}). Refusing to overwrite it "
                "— move it aside if you meant to start fresh."
            ) from exc
        return {}
    if not isinstance(data, dict):
        if strict:
            raise ConfigUnreadable(
                f"{path} is not a JSON object. Refusing to overwrite it — move it aside "
                "if you meant to start fresh."
            )
        return {}
    return _migrate(data) if migrate else data


def load_file(*, strict: bool = False) -> dict:
    """The raw machine config, migrated to v2 in memory. ``{}`` when absent. A reader's read is bounded inside
    `home_look.use_bounded_home_reads` (a drain's credential lookups): it may raise `HomeNotAnswering`, never read as ``{}``."""
    path = config_path()
    if strict:
        return _load_json_file(path, strict=True, migrate=True)
    from ...foundation.durable.home_look import load_home_file

    return load_home_file(path, lambda: _load_json_file(path, migrate=True, should_raise_os_errors=True), unread={})


def current_context_name(data: dict | None = None) -> str:
    data = load_file() if data is None else data
    return data.get(CURRENT_CONTEXT_KEY) or DEFAULT_CONTEXT


def normalize_endpoint(url: str | None) -> str:
    """`url` as two endpoints compare: stripped, no trailing slash, the scheme and host lower
    case, and https's default port (`:443`) dropped. `""` for none; a string that is not a URL
    comes back stripped. The one rule for "is this the address a key was stored for"
    (`probe.service.actions.caller.known_endpoint`, the wizard's checks)."""
    from urllib.parse import urlsplit, urlunsplit

    text = (url or "").strip().rstrip("/")
    try:
        parts = urlsplit(text)
    except ValueError:
        return text
    if not parts.scheme or not parts.netloc:
        return text
    scheme = parts.scheme.lower()
    userinfo, at, hostport = parts.netloc.rpartition("@")
    hostport = hostport.lower()
    if scheme == "https" and hostport.endswith(":443"):
        hostport = hostport[: -len(":443")]
    return urlunsplit((scheme, f"{userinfo}{at}{hostport}", parts.path.rstrip("/"), parts.query, parts.fragment))


def load_context(name: str | None = None, *, is_strict: bool = False) -> dict:
    """The flat credential dict for one context, as this computer reads it: its own key only (F1 D22), and no
    `mcp_token` saved for another server (`foundation/machine_slot`). ``{}`` when it does not exist
    (``is_strict``: only then).

    ``load_file()`` is the whole file, every context; `load_raw_context` one context with every computer's key.
    """
    context = load_raw_context(name, is_strict=is_strict)
    if MACHINES_KEY in context or TOKEN_DEVICE_KEY in context:  # neither: the top-level key, and no id is read
        context = pick_machine_credentials(context, get_this_device_id())
    return drop_moved_mcp_token(context)


def load_raw_context(name: str | None = None, *, is_strict: bool = False) -> dict:
    """One context as stored, every computer's slot in it: for the writers and sign-out, never to send a key."""
    data = load_file(strict=is_strict)
    contexts = data.get(CONTEXTS_KEY)
    if not isinstance(contexts, dict):
        return {}
    context = contexts.get(name or current_context_name(data))
    return context if isinstance(context, dict) else {}


def get_this_device_id() -> str | None:
    """This computer's saved machine id (`device_identity`), None where none was made: a read never mints one."""
    try:
        from .device_identity import read_device_instance_id

        return read_device_instance_id()
    except Exception:  # noqa: BLE001 -- no id: no slot of its own
        return None


def ensure_this_device_id() -> str | None:
    """This computer's machine id, minted on first use (a sign-in names it), None when it cannot be kept."""
    try:
        from .device_identity import device_instance_id

        return device_instance_id()
    except Exception:  # noqa: BLE001 -- no id: the key goes where it went before slots
        return None


def _write_target(path: Path) -> Path:
    """Canonical target shared by a write's lock, strict read and replacement."""
    return path.resolve()


@contextmanager
def _config_lock(path: Path | None = None, *, _resolved: bool = False):
    """Serialize read-modify-write of the config across processes.

    ``os.replace`` is atomic, not isolated: two processes (CI matrix, two worktree sessions,
    `project use` racing auto-login) can each add a context and the second write silently
    drops the first, losing its token.

    An O_EXCL lockfile, best-effort: a stale lock from a killed process is broken, never waited on forever.
    """
    requested = config_path() if path is None else path
    target = requested if _resolved else _write_target(requested)
    lock = target.with_suffix(".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    acquired = False
    for _ in range(50):
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
            acquired = True
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > 30:
                    lock.unlink(missing_ok=True)  # stale: holder died
                    continue
            except OSError:
                pass
            time.sleep(0.1)
    try:
        yield
    finally:
        if acquired:
            lock.unlink(missing_ok=True)


def _save_json_file(
    path: Path,
    data: dict,
    *,
    private: bool,
    _resolved: bool = False,
    max_bytes: int | None = None,
) -> Path:
    """Atomically replace one JSON config, optionally enforcing its output size."""
    target = path if _resolved else _write_target(path)
    payload = json.dumps(data, indent=2, sort_keys=True).encode("utf-8")
    if max_bytes is not None and len(payload) > max_bytes:
        raise ConfigUnreadable(
            f"{path} would exceed the {max_bytes}-byte size limit. Refusing to overwrite it."
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    # Write a whole file then swap: a crash mid-write would leave truncated JSON, read as {}
    # (every credential lost). The target is symlink-resolved first (os.replace would swap the
    # *link* and stop tracking a dotfiles symlink); the 0600 temp file shares its directory so the replace is atomic.
    try:
        existing_mode = target.stat().st_mode & 0o777
    except OSError:
        existing_mode = None
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".config-", suffix=".json")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
        if not private:
            os.chmod(tmp, existing_mode if existing_mode is not None else 0o644)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    if private:
        # tokens live in the machine config; keep it user-only.
        try:
            target.chmod(0o600)
        except OSError:
            pass
    return path


def save_file(data: dict) -> Path:
    path = config_path()
    _save_json_file(_write_target(path), data, private=True, _resolved=True)
    return path


def save_context(updates: dict, *, name: str | None = None) -> Path:
    """Merge ``updates`` into one context and persist the whole file.

    Read-modify-write of the *file*, so one context never drops another. A key set to None is removed. A key's own
    records (`SLOT_FIELDS`) go to this computer's slot when it has one (F1 D22); a new sign-in key goes through
    `save_machine_sign_in`. A new address leaves the old server's keys behind (`key_home.leave_keys_behind`).
    """

    def change(context: dict) -> dict:
        has_owner, base = MACHINES_KEY in context or TOKEN_DEVICE_KEY in context, updates.get(BASE_URL_KEY)
        changes = updates if not base else leave_keys_behind(
            context, updates, get_this_device_id() if has_owner else None, name or current_context_name())
        is_owned = has_owner and any(f in SLOT_FIELDS for f in changes)
        return fit_ca_bundle(update_context(context, get_this_device_id() if is_owned else None, changes), base)

    path, _, is_current = _change_context(name, change)
    if updates.get("token"):
        _clear_retired_mark(str(updates["token"]), is_current)
    return path


def save_machine_sign_in(device_id: str | None, key: str, updates: dict, *, name: str | None = None,
                         turn_on_here: Callable[[], None] | None = None, is_minted_here: bool = False) -> Path:
    """Save a sign-in's ``key`` (and ``updates`` beside it) where this computer reads it (F1 D22): its slot, or the
    top-level key with ``token_device`` when that is empty or its own; never over another computer's key. An unclaimed
    machine key is asked about once (`machine_key.fetch_key_answer`, outside the config lock). The other contexts whose
    key it replaced get it in the same write (`shared_key`): known by its machine mark, or `is_minted_here`. `probe
    login` passes `turn_on_here`, run after the save where Probe was uninstalled here (F1 N-D7) to turn it back on."""
    from .device_identity import device_file
    from .shared_key import KeyHandover

    updates, base = {field: value for field, value in updates.items() if field != TOKEN_KEY}, updates.get(BASE_URL_KEY)
    name = name or current_context_name()  # one context from the read to the write
    before = load_raw_context(name, is_strict=True)
    is_shared = bool(device_id) and is_shared_home(device_file(), device_id)
    place = choose_sign_in_place(before, device_id, key, is_shared=is_shared)
    if place is SignInPlace.ASK and is_key_move(before, base):
        place = SignInPlace.TOP_LEVEL  # asked about before the approval (`check_move`)
    if place is SignInPlace.ASK:
        from .machine_key import KeyAnswer, fetch_key_answer

        # The old key goes only where it was saved for, never to the new sign-in's server.
        answer = fetch_key_answer(get_saved_server(before), str(before[TOKEN_KEY]))
        place = SignInPlace.TOP_LEVEL if answer in (KeyAnswer.OURS, KeyAnswer.DEAD) else SignInPlace.SLOT

    def get_owner(context: dict) -> tuple:
        return context.get(TOKEN_KEY), context.get(TOKEN_DEVICE_KEY), get_slot(context, device_id)

    def change(context: dict) -> dict:
        chosen = place
        if get_owner(context) != get_owner(before):  # changed meanwhile: decided again, with no asking
            again = choose_sign_in_place(context, device_id, key, is_shared=is_shared)
            chosen = SignInPlace.SLOT if again is SignInPlace.ASK else again
        changes = leave_keys_behind(context, updates, device_id, name, chosen)
        return fit_ca_bundle(write_sign_in(context, device_id, key, changes, chosen), base)

    handover = KeyHandover.prepare(name, device_id, key, updates, is_shared_home=is_shared,
                                   is_minted_here=is_minted_here)
    path, _, is_current = _change_context(name, change, change_others=handover.apply if handover else None)
    is_current = is_current or (handover is not None and load_context().get(TOKEN_KEY) == key)
    _clear_retired_mark(key, is_current, turn_on_here=turn_on_here)
    return path


def clear_machine_sign_in(device_id: str | None, name: str | None = None) -> bool:
    """Sign this computer out of one context (F1 D28): its key goes; the shared keys and the context itself go
    only when no other computer's key is left (as `clear_context`), decided under the lock. True when cleared."""
    return not _clear_context(name, lambda context: remove_sign_in(context, device_id))[1]


#: Fingerprints of keys `stamp_token_device` looked at in this process.
_stamp_checked: set[str] = set()


def stamp_token_device(token: str | None) -> None:
    """F1 D23: the server accepted the context's top-level machine key from this computer: name it the owner
    (``token_device``), looked at once per key per process. Never on a shared home, where an acceptance proves
    nothing while the server's device check is off. Never raises."""
    import hashlib

    fingerprint = hashlib.sha256(token.encode("utf-8")).hexdigest() if token else ""
    if not fingerprint or fingerprint in _stamp_checked:
        return
    _stamp_checked.add(fingerprint)
    try:
        from .device_identity import device_file

        context = load_raw_context()
        device_id = get_this_device_id()
        if (context.get(TOKEN_KEY) != token or context.get(TOKEN_DEVICE_KEY) or MACHINES_KEY in context
                or not is_machine_marked(context) or not device_id or is_shared_home(device_file(), device_id)):
            return

        def change(current: dict) -> dict:
            if current.get(TOKEN_KEY) == token and not current.get(TOKEN_DEVICE_KEY) and MACHINES_KEY not in current:
                current[TOKEN_DEVICE_KEY] = device_id
            return current

        _change_context(None, change)
    except Exception:  # noqa: BLE001 -- a note; the key works either way
        return


def _change_context(name: str | None, change: Callable[[dict], dict],
                    change_others: Callable[[dict], None] | None = None) -> tuple[Path, dict, bool]:
    """``change`` one context under the config lock, ``change_others`` the whole dict of them in the same write:
    (path, the new context, whether it is the active one)."""
    path = config_path()
    target_path = _write_target(path)
    with _config_lock(target_path, _resolved=True):
        data = _load_json_file(target_path, strict=True, migrate=True) or {
            VERSION_KEY: CONFIG_VERSION, CURRENT_CONTEXT_KEY: DEFAULT_CONTEXT, CONTEXTS_KEY: {}}
        data.setdefault(CONTEXTS_KEY, {})
        target = name or current_context_name(data)
        context = change(dict(data[CONTEXTS_KEY].get(target) or {}))
        data[CONTEXTS_KEY][target] = context
        if change_others is not None:
            change_others(data[CONTEXTS_KEY])
        data[CURRENT_CONTEXT_KEY] = data.get(CURRENT_CONTEXT_KEY) or target
        data[VERSION_KEY] = CONFIG_VERSION
        _save_json_file(target_path, data, private=True, _resolved=True)
    return path, context, data[CURRENT_CONTEXT_KEY] == target


def _clear_retired_mark(token: str, is_current: bool, *, turn_on_here: Callable[[], None] | None = None) -> None:
    """A sign-in (a new key): a machine Probe retired (its old key refused for good) starts services again (T6).
    The refused key written back (a context copied or migrated), a key for another context, or one saved to a
    job's own config (`PROBE_CONFIG_PATH`) is no sign-in here. Probe uninstalled here (F1 N-D7): only `probe
    login` (`turn_on_here`), never a background key save (the machine-key upgrade)."""
    if not is_current or os.environ.get(CONFIG_PATH_ENV):
        return
    from ...foundation.retired_mark import clear_retired_mark, get_fingerprint, load_retired_mark

    mark = load_retired_mark()
    if mark is not None and mark.is_uninstalled_here and turn_on_here is not None:
        turn_on_here()
    elif mark is not None and mark.fingerprint != get_fingerprint(token):
        clear_retired_mark(mark.fingerprint)


def use_context(name: str) -> Path:
    """Make ``name`` active, creating it empty if it does not exist yet."""
    path = config_path()
    target_path = _write_target(path)
    with _config_lock(target_path, _resolved=True):
        data = _load_json_file(target_path, strict=True, migrate=True) or {
            VERSION_KEY: CONFIG_VERSION,
            CONTEXTS_KEY: {},
        }
        data.setdefault(CONTEXTS_KEY, {}).setdefault(name, {})
        data[CURRENT_CONTEXT_KEY] = name
        data[VERSION_KEY] = CONFIG_VERSION
        _save_json_file(target_path, data, private=True, _resolved=True)
        return path


def delete_context(name: str) -> Path:
    """Drop a context; if it was active, ``current_context`` falls back to a remaining one (or the default name)."""
    path = config_path()
    target_path = _write_target(path)
    with _config_lock(target_path, _resolved=True):
        data = _load_json_file(target_path, strict=True, migrate=True)
        contexts = data.get(CONTEXTS_KEY) or {}
        contexts.pop(name, None)
        data[CONTEXTS_KEY] = contexts
        if data.get(CURRENT_CONTEXT_KEY) == name:
            data[CURRENT_CONTEXT_KEY] = next(iter(contexts), DEFAULT_CONTEXT)
        _save_json_file(target_path, data, private=True, _resolved=True)
        return path


def clear_context(name: str | None = None) -> Path:
    """Strip credentials from one context, leaving other contexts untouched.

    Not the whole file: logging out of staging must not sign you out of prod.
    """
    return _clear_context(name, lambda context: {})[0]


def _clear_context(name: str | None, change: Callable[[dict], dict]) -> tuple[Path, dict]:
    """``change`` one context under the config lock, ``{}`` wiping it: (path, what is left)."""
    path = config_path()
    target_path = _write_target(path)
    with _config_lock(target_path, _resolved=True):
        data = _load_json_file(target_path, strict=True, migrate=True)
        contexts = data.get(CONTEXTS_KEY)
        if not isinstance(contexts, dict):
            return path, {}
        target = name or current_context_name(data)
        left: dict = {}
        if target in contexts:
            # Wipe, do not subtract known keys: removing only `_CONTEXT_KEYS` would fail OPEN
            # (`_migrate` carries unknown keys, so an unfamiliar credential would survive logout).
            left = change(contexts[target]) if isinstance(contexts[target], dict) else {}
            contexts[target] = left
        data[CONTEXTS_KEY] = contexts
        # Strip stray TOP-LEVEL credentials too: an OLDER probe could write `token` at the root
        # of a v2 file (`_migrate` leaves it), outliving every logout and still authenticating.
        for key in _CONTEXT_KEYS:
            data.pop(key, None)
        _save_json_file(target_path, data, private=True, _resolved=True)
        return path, left


def clear_file() -> None:
    path = config_path()
    try:
        path.unlink()
    except FileNotFoundError:
        pass


@dataclass
class Settings:
    base_url: str
    token: str | None = None
    mcp_token: str | None = None
    service_token: str | None = None
    ingest_token: str | None = None
    hmac_secret: str | None = None
    workspace: str | None = None
    project: str | None = None
    #: This computer's workspace limit (`workspace_limit`), None for the whole team. Only
    #: `resolve()` fills it: hand-built `Settings` (sign-in, key checks, logout) carry none.
    workspace_limit: "WorkspaceLimit | None" = None
    #: Where `workspace` came from; only `resolve()` fills it (None: hand-built, never dropped).
    workspace_source: WorkspaceSource | None = None
    #: Where `project` came from; only `resolve()` fills it (None: hand-built, read as explicit).
    project_source: ProjectSource | None = None
    #: Set when a personal token and a team API key were given at the same explicit rank (both arguments, or
    #: PROBE_TOKEN and PROBE_SERVICE_TOKEN): a `/v1` request raises it as an AuthError (`credential_choice.py`).
    credential_conflict: str | None = None
    #: `/v1` sends `service_token`, not `token`: a key given more explicitly than the stored login (D13). The
    #: login stays on `token` for sign-in and identity checks (`credential_choice.py`).
    should_use_service_token: bool = False
    #: `X-Probe-Key-Limit` every request sends (`daemon`, `read`), None for the full key. `resolve()` reads
    #: `PROBE_KEY_LIMIT`; the MCP pool and the drain set it themselves (`machine_key.py`).
    key_limit: str | None = None
    #: Why a self-hosted server's key was left out: these settings aim at us (`key_home`). A request that needs it
    #: raises this as an AuthError.
    foreign_key: str | None = None

    def get_api_bearer(self) -> str | None:
        """The credential a `/v1` request carries."""
        if self.should_use_service_token:
            return self.service_token
        return self.token or self.service_token

    def get_bearer_run_id(self) -> str | None:
        """The one run `get_api_bearer` may write, when it is a per-run token; None for a login or
        a team key (a run token on `token` that a team key outranks restricts nothing)."""
        return run_token_run_id(self.get_api_bearer())


def resolve(
    *,
    base_url: str | None = None,
    token: str | None = None,
    mcp_token: str | None = None,
    service_token: str | None = None,
    ingest_token: str | None = None,
    hmac_secret: str | None = None,
    workspace: str | None = None,
    project: str | None = None,
    context: str | None = None,
    env: Mapping[str, str] | None = None,
    is_strict: bool = False,
    left_keys: Iterable[str] = (),
) -> Settings:
    """Merge explicit args, env, and the config file into one Settings object.

    `env`: variables to read instead of this process's (the daemon host answers a session's
    read with that session's key and URL: `probe.daemon.host.reads`). The config file is found as always.
    `is_strict`: a config that exists but cannot be read raises `ConfigUnreadable` instead of reading as empty.
    `left_keys`: fields of the file read as absent (`key_home`)."""
    from .workspace_limit import Source, resolve_limit

    env = os.environ if env is None else env
    file = {field: value for field, value in load_context(context, is_strict=is_strict).items() if field not in left_keys}
    anchor = file.get(WORKSPACE_KEY) if isinstance(file.get(WORKSPACE_KEY), dict) else {}
    limit = resolve_limit(file, env)
    # A job limited by `PROBE_WORKSPACE_LIMIT` files into that workspace too unless
    # PROBE_WORKSPACE says otherwise (else it would create work it cannot see).
    env_limited = limit.ref if limit is not None and limit.source is Source.ENV and env.get(
        LIMIT_ENV, ""
    ).strip() else None
    sources = (
        (workspace, WorkspaceSource.EXPLICIT),
        (env.get(WORKSPACE_ENV), WorkspaceSource.ENV),
        (env_limited, WorkspaceSource.LIMIT),
        (anchor.get(ID_KEY), WorkspaceSource.PIN),
    )
    workspace_source = next((source for value, source in sources if value), None)
    projects = (
        (project, ProjectSource.EXPLICIT),
        (env.get(PROJECT_ENV), ProjectSource.ENV),
        (anchor.get(PROJECT_KEY), ProjectSource.CONTEXT),
    )
    project, project_source = next(((value, source) for value, source in projects if value), (None, None))
    # D13: a team key given more explicitly than a personal token outranks it (a server's PROBE_SERVICE_TOKEN
    # beats a login stored on the box); a tie as arguments or env vars is refused on use.
    service_token_env, token_env = env.get(SERVICE_TOKEN_ENV), read_env_token(env)
    credential = choose_api_credential(
        token or token_env or file.get(TOKEN_KEY),
        rank_of(token, token_env, file.get(TOKEN_KEY)),
        service_token or service_token_env or file.get(SERVICE_TOKEN_KEY),
        rank_of(service_token, service_token_env, file.get(SERVICE_TOKEN_KEY)),
    )
    # PROBE_BASE_URL must outrank the context file: hosted MCP pods set it
    # (deploy/mcp/k8s.yaml) to the in-cluster service, and a context outranking it would
    # point production at the wrong API while /healthz stays 200 (tests/test_config_contexts.py).
    if base_url:
        note_asked_server(base_url)
    base_url = (base_url or env.get(BASE_URL_ENV) or file.get(BASE_URL_KEY) or DEFAULT_BASE_URL).rstrip("/")
    return drop_refused_keys(Settings(
        base_url=base_url,
        token=token or token_env or file.get(TOKEN_KEY),
        # A team API key (probe_svc_): team-scoped and read-only, it reads as the admin who made it.
        service_token=service_token or service_token_env or file.get(SERVICE_TOKEN_KEY),
        credential_conflict=credential.conflict,
        should_use_service_token=credential.should_use_service_token,
        # Env first keeps shells exporting PROBE_MCP_TOKEN working. Never falls back to `token` (writable), nor to
        # one a person saved for another server than this call's.
        mcp_token=mcp_token or env.get(MCP_TOKEN_ENV) or drop_moved_mcp_token(
            {**file, BASE_URL_KEY: base_url}).get(MCP_TOKEN_KEY),
        ingest_token=(
            ingest_token or env.get(INGEST_TOKEN_ENV) or file.get(INGEST_TOKEN_KEY)
        ),
        hmac_secret=(hmac_secret or env.get(HMAC_SECRET_ENV) or file.get(HMAC_SECRET_KEY)),
        # Ambient anchors are a convenience: an explicit flag or env var wins, so CI never depends on a developer's context.
        workspace=workspace or env.get(WORKSPACE_ENV) or env_limited or anchor.get(ID_KEY),
        project=project,
        workspace_limit=limit,
        workspace_source=workspace_source,
        project_source=project_source,
        key_limit=(env.get(KEY_LIMIT_ENV) or "").strip() or None,
    ), file)


# -- probe.init() behaviour (plan 2.5) ----------------------------------------
MODE_ENV = "PROBE_MODE"
INIT_TIMEOUT_ENV = "PROBE_INIT_TIMEOUT_SEC"
DEFAULT_INIT_TIMEOUT_SEC = 90.0


class Mode(StrEnum):
    """What ``probe.init()`` does. W&B's ``WANDB_MODE`` vocabulary."""

    #: Talk to the API (the default).
    ONLINE = "online"
    #: Return a run that does nothing: no client, no network, no outbox.
    DISABLED = "disabled"
    #: Train with no API and deliver later with `probe sync` (plan 2.12).
    OFFLINE = "offline"


def resolve_mode(explicit: str | None = None, *, token: str | None = None) -> Mode:
    """``probe.init(mode=)``, else ``PROBE_MODE``, else online; disabled under a read-only seat (`get_seat_mode`).
    ``token``: the caller's own key, when it is not the one this process finds.

    An unknown value RAISES, not falls back to online: ``PROBE_MODE=disable`` must not quietly go online."""
    raw = explicit if explicit is not None else os.environ.get(MODE_ENV, "")
    value = str(raw).strip().lower() or Mode.ONLINE.value
    try:
        mode = Mode(value)
    except ValueError:
        from ..errors import ValidationError

        choices = ", ".join(mode.value for mode in Mode)
        raise ValidationError(f"{MODE_ENV}={raw!r} is not a mode; use one of: {choices}") from None
    return get_seat_mode(mode, token)


def init_timeout_seconds() -> float:
    """``PROBE_INIT_TIMEOUT_SEC`` (default 90). 0 keeps the old quick-fail behaviour;
    an unreadable value warns and keeps the default."""
    raw = os.environ.get(INIT_TIMEOUT_ENV, "").strip()
    if not raw:
        return DEFAULT_INIT_TIMEOUT_SEC
    try:
        return max(0.0, float(raw))
    except ValueError:
        from ...foundation.safe_warn import safe_warn

        safe_warn.warn(
            f"{INIT_TIMEOUT_ENV}={raw!r} is not a number of seconds; "
            f"using {DEFAULT_INIT_TIMEOUT_SEC:g}"
        )
        return DEFAULT_INIT_TIMEOUT_SEC
