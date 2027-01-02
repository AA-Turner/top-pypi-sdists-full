"""The machine key: which key the daemon and the MCP server send, and with which `X-Probe-Key-Limit`.

One key per machine (one-machine-key plan, PR5). Why the config marker looks as it does: DESIGN.md ("machine_key.py").
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from probe.foundation.compat.compat import StrEnum
from probe.foundation.key_limit import KeyLimit, make_limit_headers
from probe.foundation.machine_slot import (
    PERSON_MCP_TOKEN_KEY,
    drop_moved_mcp_token,
    get_person_token_server,
    can_send_key,
)

if TYPE_CHECKING:
    import urllib.request

#: Context keys a sign-in or the upgrade writes beside `token` once it is the machine key (PR6 writes them with
#: `make_machine_key_marker`). The fingerprint ties the mark to that one key, so an older CLI that writes another
#: `token` and leaves the mark behind never turns its key into "the machine key".
TOKEN_KIND_KEY = "token_kind"
TOKEN_SHA256_KEY = "token_sha256"
MACHINE_TOKEN_KIND = "machine"
#: Hex characters of sha256(token) the mark keeps (64 bits: enough to tell two keys apart).
_FINGERPRINT_HEX_LEN = 16

#: The fingerprint of the machine key a daemon worker got its first answer with (D20): the upgrade lets the old
#: `companion_token` go only once it matches.
DAEMON_ON_KEY = "machine_key_daemon"
#: `{"fingerprint", "at"}`: the server refused to upgrade that sign-in key (another machine's copy, an older
#: server). The service asks again a day later (`REFUSAL_RETRY_S`) or once the key changes.
REFUSED_KEY = "machine_key_refused"
REFUSAL_RETRY_S = 24 * 3600.0
#: The Probe service's pid, set on the upgrade child it starts: the restart a switch owes is owed while that very
#: process runs (`cli/install/machine_key/restart.py`). Unset (a pass run by hand): no service to restart.
SERVICE_PID_ENV = "PROBE_MACHINE_KEY_SERVICE_PID"

#: The prefix of a sign-in key, the machine key's included (D1: `probe_pat_`, its role says the kind).
PAT_PREFIX = "probe_pat_"
#: Set to the machine key's fingerprint once the upgrade has nothing old left to let go (`probe.cli.install.machine_key`):
#: the Probe service stops starting it.
DONE_KEY = "machine_key_done"

#: The legacy per-purpose keys: read only on a machine with no machine key (PR6 retires them).
MCP_TOKEN_KEY = "mcp_token"
COMPANION_TOKEN_KEY = "companion_token"
#: The daemon's own key from the environment (`probe.daemon.agent.model.model.ENV_KEY`).
DAEMON_KEY_ENV = "PROBE_DAEMON_KEY"
MCP_TOKEN_ENV = "PROBE_MCP_TOKEN"


class MainKeyKind(StrEnum):
    """What the context's `token` is (`probe doctor`'s Key row)."""

    MACHINE = "machine"
    """This machine's one key."""
    SIGN_IN = "sign_in"
    """A sign-in key from before the machine key (or one with no machine to bind, D12)."""


def get_main_key_kind(context: Mapping | None) -> MainKeyKind | None:
    """The kind of the context's `token`, or None when it holds none."""
    if load_machine_key(context) is not None:
        return MainKeyKind.MACHINE
    token = context.get("token") if isinstance(context, Mapping) else None
    return MainKeyKind.SIGN_IN if isinstance(token, str) and token.strip() else None


@dataclass(frozen=True)
class LimitedKey:
    """A bearer key and what every request made with it sends beside it. The one builder of a raw request's key
    headers in this package (F1 D21; `tests/test_key_headers_guard.py` refuses another)."""

    token: str
    limit: KeyLimit | str | None

    def get_auth_headers(self) -> dict[str, str]:
        """`Authorization`, `X-Probe-Key-Limit`, this computer's `X-Probe-Device` and the client version: never one
        without the others. The server takes a machine key only from its own computer (F1 D18), so a request
        sent without the id is refused once it requires one."""
        from probe import __version__
        from probe.foundation.request_identity.request_identity import client_version_headers
        from probe.foundation.request_identity.surface import Surface
        from probe.sdk.settings.device_identity import get_device_headers

        return {
            "Authorization": f"Bearer {self.token}",
            **make_limit_headers(self.limit),
            **get_device_headers(should_mint=False),  # read, never minted: the id this key was minted beside
            **client_version_headers(Surface.CLI.value, __version__),
        }

    def add_to_request(self, request: urllib.request.Request) -> None:
        """Put `get_auth_headers` on a urllib request, the key unredirected (urllib would carry it to a
        `Location` host)."""
        headers = self.get_auth_headers()
        request.add_unredirected_header("Authorization", headers.pop("Authorization"))
        for name, value in headers.items():
            request.add_header(name, value)


def get_token_fingerprint(token: str) -> str:
    """The mark's fingerprint of `token`."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()[:_FINGERPRINT_HEX_LEN]


def make_machine_key_marker(token: str | None) -> dict[str, str | None]:
    """The context keys that mark `token` as the machine key, for `save_context` with the token itself.
    None clears the mark (a sign-in that stored a plain `api` key)."""
    if not token:
        return {TOKEN_KIND_KEY: None, TOKEN_SHA256_KEY: None}
    return {TOKEN_KIND_KEY: MACHINE_TOKEN_KIND, TOKEN_SHA256_KEY: get_token_fingerprint(token)}


def load_machine_key(context: Mapping | None) -> str | None:
    """The context's `token` when it is marked as the machine key, else None."""
    if not isinstance(context, Mapping):
        return None
    token = context.get("token")
    if not isinstance(token, str) or not token.strip():
        return None
    if context.get(TOKEN_KIND_KEY) != MACHINE_TOKEN_KIND:
        return None
    if context.get(TOKEN_SHA256_KEY) != get_token_fingerprint(token.strip()):
        return None
    return token.strip()


def can_capture_with_machine_key(folder: Path, context: Mapping, pinned_url: str | None = None, *,
                                 should_ignore_stop: bool = False) -> bool:
    """The local tap must be enabled (`should_ignore_stop`: or would be, its `.disabled` gone) and its server must match
    this computer's active key."""
    from probe.sdk.settings.hosted import is_same_service
    from probe.sdk.settings.settings import normalize_endpoint

    key = load_machine_key(context)
    if not folder.is_dir() or key is None or ((folder / ".disabled").exists() and not should_ignore_stop):
        return False
    home = normalize_endpoint(str(context.get("base_url") or ""))
    url = normalize_endpoint(os.environ.get("PROBE_BASE_URL")) or normalize_endpoint(pinned_url) or home
    return bool(home) and is_same_service(url, home) and can_send_key(key, url, context)


def has_machine_key(context: Mapping | None) -> bool:
    """Does the context hold a machine key?"""
    return load_machine_key(context) is not None


def make_person_mcp_token_update(token: str | None, base_url: str | None = None) -> dict:
    """The `save_context` update that saves `token` as the person's own read-only token at `base_url`; None removes it.
    Nothing but that person replaces it or lets it go. The mark ties it to one token at one server, so a token a
    sign-in writes over it is never taken for theirs, and theirs is never sent to a server the context moved to."""
    mark = {"fingerprint": get_token_fingerprint(token), "base_url": base_url} if token else None
    return {MCP_TOKEN_KEY: token, PERSON_MCP_TOKEN_KEY: mark}


def get_person_mcp_token(context: Mapping | None) -> str | None:
    """The context's `mcp_token` when a person saved it for the server the context names, else None (one a sign-in
    saved, or from before the mark)."""
    from .hosted import is_same_service
    from .key_home import get_saved_server

    context = context if isinstance(context, Mapping) else {}
    is_here = is_same_service(get_person_token_server(context), get_saved_server(context))
    return _get_text(context.get(MCP_TOKEN_KEY)) if is_here else None


def get_mcp_token_server(context: Mapping) -> str:
    """The server the context's `mcp_token` is for: the one a person saved it for, else the context's own. Read from
    the context as stored: `load_context` leaves out a token whose account moved to another server."""
    from .key_home import get_saved_server

    return get_person_token_server(context) or get_saved_server(context)


def find_person_mcp_tokens(base_url: str | None, *, skip: str | None = None) -> dict[str, str]:
    """The tokens a person saved for the server at `base_url`, by context, other than `skip`'s. The server keeps one
    `mcp` key per computer, person and team, so what one context lets go or replaces may be another's. Raises
    `ConfigUnreadable` rather than read an unreadable config as none saved."""
    from .hosted import is_same_service
    from .key_home import get_saved_server
    from .settings import CONTEXTS_KEY, DEFAULT_BASE_URL, load_file

    contexts = load_file(strict=True).get(CONTEXTS_KEY)
    found: dict[str, str] = {}
    for name, context in (contexts.items() if isinstance(contexts, dict) else ()):
        token = get_person_mcp_token(context)
        if token and name != skip and is_same_service(get_saved_server(context), base_url or DEFAULT_BASE_URL):
            found[name] = token
    return found


def _get_text(value: object) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def get_daemon_key(context: Mapping | None, env: Mapping[str, str] | None = None) -> LimitedKey | None:
    """The daemon's key, always with the `daemon` limit: `PROBE_DAEMON_KEY`, else the machine key, else the
    legacy `companion_token`. None: no daemon key on this machine."""
    env = os.environ if env is None else env
    context = context if isinstance(context, Mapping) else {}
    token = _get_text(env.get(DAEMON_KEY_ENV)) or load_machine_key(context) or _get_text(
        context.get(COMPANION_TOKEN_KEY)
    )
    return LimitedKey(token, KeyLimit.DAEMON) if token else None


def get_mcp_key(context: Mapping | None, env: Mapping[str, str] | None = None, *,
                base_url: str | None = None) -> LimitedKey | None:
    """The local MCP server's key, always with the `read` limit: `PROBE_MCP_TOKEN`, else the machine key, else
    the legacy `mcp_token`. Never a bare `token` that is not the machine key (a plain `api` key may write).
    `base_url`: the server this call goes to (`--base-url` or PROBE_BASE_URL can name another than the context's):
    a token a person saved for another one is left out, and a self-hosted server's key when the server is ours."""
    from .settings import BASE_URL_KEY

    env = os.environ if env is None else env
    context = dict(context) if isinstance(context, Mapping) else {}
    saved = context
    if base_url:
        context = drop_moved_mcp_token({**context, BASE_URL_KEY: base_url})
    token = _get_text(env.get(MCP_TOKEN_ENV)) or load_machine_key(context) or _get_text(
        context.get(MCP_TOKEN_KEY)
    )
    if base_url and not can_send_key(token, base_url, saved):
        return None
    return LimitedKey(token, KeyLimit.READ) if token else None


def save_daemon_on_machine_key(token: str) -> bool | None:
    """A daemon worker got an answer with `token`: when it is the context's machine key, note it (`DAEMON_ON_KEY`,
    its fingerprint) so the upgrade lets the old daemon key go (D20). True: written now; False: nothing to write
    (another key, or noted already); None: the write failed, worth trying again. Never raises."""
    try:
        from probe.sdk.settings.settings import load_context, save_context

        context = load_context() or {}
        machine_key = load_machine_key(context)
        fingerprint = get_token_fingerprint(token.strip())
        if machine_key is None or machine_key != token.strip() or context.get(DAEMON_ON_KEY) == fingerprint:
            return False
        save_context({DAEMON_ON_KEY: fingerprint})
        return True
    except Exception:  # noqa: BLE001 -- a note the upgrade waits on; the daemon runs either way
        return None


def is_daemon_on_machine_key(context: Mapping | None) -> bool:
    """Has a daemon worker got an answer with the context's machine key (`save_daemon_on_machine_key`)?"""
    machine_key = load_machine_key(context)
    return machine_key is not None and (context or {}).get(DAEMON_ON_KEY) == get_token_fingerprint(machine_key)


def get_daemon_auth_headers(token: str) -> dict[str, str]:
    """What every request the daemon (or the service for it) makes with the daemon's key carries: the key and
    `X-Probe-Key-Limit: daemon`, whichever key it is (on a legacy companion key the limit changes nothing)."""
    return LimitedKey(token, KeyLimit.DAEMON).get_auth_headers()


def get_upload_headers(bearer: str) -> dict[str, str]:
    """What goes beside `Authorization` on the transcript doors (`wire.set_auth_headers_provider`; the tap's
    `machine_key.get_upload_headers`, twin): for the context's machine key, the `daemon` limit and this machine's
    id (D16, D19: only an upload naming its own machine counts); for any other key, nothing. Never raises."""
    try:
        from probe.foundation.request_identity.request_identity import device_headers
        from probe.sdk.settings.device_identity import device_instance_id
        from probe.sdk.settings.settings import load_context

        if not bearer or bearer != load_machine_key(load_context() or {}):
            return {}
        return {**make_limit_headers(KeyLimit.DAEMON), **device_headers(device_instance_id())}
    except Exception:  # noqa: BLE001 -- no limit known: the key goes alone, and the server refuses what it must
        return {}


def is_upgrade_owed(env: Mapping[str, str] | None = None) -> bool:
    """Is a pass of the machine-key upgrade worth starting (the Probe service's cheap look, no server)? A
    `probe_pat_` sign-in key in the config, none in the environment, not marked done for the machine key it
    holds, and a machine id here. Never raises."""
    from probe.sdk.settings.settings import load_context

    env = os.environ if env is None else env
    try:
        context = load_context() or {}
    except Exception:  # noqa: BLE001 -- an unreadable config has nothing to upgrade
        return False
    token = _get_text(context.get("token")) or ""
    if not token.startswith(PAT_PREFIX) or _get_text(env.get("PROBE_TOKEN")):
        return False
    if has_machine_key(context) and context.get(DONE_KEY) == get_token_fingerprint(token):
        return False
    if is_refusal_recent(context, token):
        return False
    try:
        from probe.sdk.settings.device_identity import device_instance_id

        # No machine id, no machine key (D12): no child every cycle. A shared home keeps its key (F1 D25).
        return bool(device_instance_id()) and not is_shared_home_here()
    except Exception:  # noqa: BLE001 -- an unreadable id is none
        return False


def is_shared_home_here(name: str | None = None) -> bool:
    """Does another computer use this home (F1 D25)? Its device file beside this one's, or its key in the context
    (a slot, or the top-level key named as another's). The upgrade's promote would make a shared `api` key one
    computer's machine key and refuse every other one, so it is skipped here."""
    from probe.foundation.machine_slot import has_other_machine_key, is_shared_home
    from probe.sdk.settings.device_identity import device_file, read_device_instance_id
    from probe.sdk.settings.settings import load_raw_context

    device_id = read_device_instance_id()
    return is_shared_home(device_file(), device_id) or has_other_machine_key(load_raw_context(name), device_id)


class KeyAnswer(StrEnum):
    """What `GET /v1/me` said of an unclaimed machine key sent with this computer's id (F1 D22)."""

    OURS = "ours"
    """200: accepted from this computer."""
    DEAD = "dead"
    """Probe's JSON 401 that is not `wrong_machine`: revoked (often by this very sign-in) or unknown, so no computer
    holds it."""
    OTHER_MACHINE = "other_machine"
    """401 `wrong_machine`: another computer's live key."""
    NO_ANSWER = "no_answer"
    """Anything else, or no answer."""


def fetch_key_answer(base_url: str, token: str, timeout: float = 5.0) -> KeyAnswer:
    """What `GET /v1/me` answers for `token` sent with this computer's id: is an unclaimed machine key this
    computer's to replace (F1 D22)? Never raises."""
    import json
    import urllib.error
    import urllib.request

    from probe.foundation.tls.tls import ssl_context

    from .sign_in_here import read_other_machine_key

    if not can_send_key(token, base_url):
        return KeyAnswer.NO_ANSWER
    request = urllib.request.Request(f"{base_url.rstrip('/')}/v1/me", method="GET")
    LimitedKey(token, None).add_to_request(request)
    try:
        with urllib.request.urlopen(request, timeout=timeout, context=ssl_context()) as response:  # noqa: S310 -- the context's own API
            return KeyAnswer.OURS if response.status == 200 else KeyAnswer.NO_ANSWER
    except urllib.error.HTTPError as exc:
        if exc.code != 401:
            return KeyAnswer.NO_ANSWER
        try:
            body = json.loads(exc.read(64 * 1024).decode("utf-8"))
        except Exception:  # noqa: BLE001 -- not Probe's answer (a proxy page, a cut body): proves nothing
            return KeyAnswer.NO_ANSWER
        if not isinstance(body, dict):
            return KeyAnswer.NO_ANSWER
        return KeyAnswer.OTHER_MACHINE if read_other_machine_key(401, body, token) else KeyAnswer.DEAD
    except Exception:  # noqa: BLE001 -- no answer is an answer: the key goes to a slot
        return KeyAnswer.NO_ANSWER


def make_refusal_record(token: str, now: float | None = None) -> dict[str, dict]:
    """The context update that notes the server refused to upgrade `token` (`REFUSED_KEY`)."""
    import time

    return {REFUSED_KEY: {"fingerprint": get_token_fingerprint(token), "at": time.time() if now is None else now}}


def is_refusal_recent(context: Mapping | None, token: str, now: float | None = None) -> bool:
    """Did the server refuse to upgrade this very `token` less than `REFUSAL_RETRY_S` ago? Never raises."""
    import time

    record = (context or {}).get(REFUSED_KEY) if isinstance(context, Mapping) else None
    if not isinstance(record, Mapping) or record.get("fingerprint") != get_token_fingerprint(token.strip()):
        return False
    at = record.get("at")
    if not isinstance(at, (int, float)):
        return False
    age = (time.time() if now is None else now) - at
    return 0 <= age < REFUSAL_RETRY_S
