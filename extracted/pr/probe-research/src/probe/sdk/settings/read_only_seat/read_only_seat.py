"""The read-only seat as this process meets it (team-seats D23): what `/v1/me` and a refusal write to the mark, and
whether the key this process sends is a read-only person's. The mark is this computer's login only: a job's own key,
a run token or a daemon key never marks it. Nothing here raises: the mark is a note, and the server refuses anyway.

A key is asked about as `token`: None is the key this process sends (the environment's, else the login's), and "" is
a key that is not a login's, which no mark holds back."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from probe.generated.api_paths import ME

from ....foundation.safe_warn import safe_warn
from ....foundation.read_only_seat import SeatMark, clear_seat_mark, save_seat_mark
from . import seat_memory
from .seat_memory import SeatMemory, get_seat_memory, reload_memories

if TYPE_CHECKING:
    from ...errors import ScopeError
    from ..settings import Mode

#: `/v1/me`'s `role`, and the refusal's `code` (`app/core/context/roles.py`, `TeamRole.READ_ONLY`).
READ_ONLY_ROLE = "read_only"
READ_ONLY_CODE = "read_only_seat"
#: What a read-only seat's sentence is when no server sent one: `{team}` from `/v1/me`.
SEAT_MESSAGE = "Your seat on {team} is read-only. Ask an owner to change it."

_has_warned = False


def record_role(token: str | None, base_url: str, me: object) -> None:
    """`/v1/me` answered `token`: mark its login read-only, or end its mark. An answer without a role (an older
    server) changes nothing."""
    from ..key_refusal import is_login

    try:
        if token and _get_role(me) and is_login(token, base_url):
            _save_role(_get_config(), token, base_url, me)
    except Exception:  # noqa: BLE001 -- see the module docstring
        pass


def ask_role(config: Path, token: str, base_url: str) -> bool:
    """`GET /v1/me` with the marked login `token`, and its answer in `config`'s mark. No answer changes nothing.
    True: the server says this login may write, whether or not the mark could be taken off the disk."""
    from ...delivery.transport.transport import Transport
    from ..settings import Settings

    transport = Transport(Settings(base_url=base_url, token=token), max_retries=0)
    try:
        response = transport.request("GET", ME, idempotent=True, timeout=seat_memory.ASK_TIMEOUT_S)
        me = response.json() if response.content else None
        role = _get_role(me)
        if role:
            _save_role(config, token, base_url, me)
        return role is not None and role != READ_ONLY_ROLE
    except Exception:  # noqa: BLE001 -- offline: the mark stands
        return False
    finally:
        transport.close()


def _get_role(me: object) -> str | None:
    role = me.get("role") if isinstance(me, dict) else None
    return role if isinstance(role, str) and role else None


def _save_role(config: Path, token: str, base_url: str, me: object) -> None:
    if _get_role(me) != READ_ONLY_ROLE:
        clear_seat_mark(config, token)
    else:
        team = me.get("team")  # type: ignore[attr-defined]
        name = team.get("name") if isinstance(team, dict) else None
        seat_memory.forget_writer(config, token)
        save_seat_mark(config, token, SEAT_MESSAGE.format(team=name or "this team"), base_url)
    reload_memories(config)


def record_refusal(token: str | None, base_url: str, detail: object) -> None:
    """A 403 answered `token`: mark its login when the refusal is the read-only seat's."""
    from ..key_refusal import is_login

    try:
        if is_read_only_refusal(detail) and token and is_login(token, base_url):
            message = str(detail.get("message") or SEAT_MESSAGE.format(team="this team"))  # type: ignore[union-attr]
            seat_memory.forget_writer(_get_config(), token)
            save_seat_mark(_get_config(), token, message, base_url)
            reload_memories(_get_config())
    except Exception:  # noqa: BLE001 -- see the module docstring
        pass


def record_daemon_refusal(base_url: str, detail: object) -> None:
    """The daemon's key was refused: its own key, held to the login's person (`identity_check`), so the login's mark."""
    try:
        if is_read_only_refusal(detail):
            from ..settings import load_context

            record_refusal(load_context().get("token"), base_url, detail)
    except Exception:  # noqa: BLE001 -- see the module docstring
        pass


def is_read_only_refusal(detail: object) -> bool:
    return isinstance(detail, dict) and detail.get("code") == READ_ONLY_CODE


def make_seat_refusal(seat: SeatMark) -> ScopeError:
    """The server's own refusal, for a write or a run that must not be dropped silently."""
    from ...errors import ScopeError

    return ScopeError(seat.message, status=403, detail={"code": READ_ONLY_CODE, "message": seat.message})


def load_read_only_seat(token: str | None = None) -> SeatMark | None:
    """The mark of `token`'s login as the file says now, or None. One failed `stat` where no login is marked."""
    try:
        memory = find_seat_memory(token)
        return memory.load() if memory is not None else None
    except Exception:  # noqa: BLE001 -- see the module docstring
        return None


def fetch_read_only_seat(token: str | None = None) -> SeatMark | None:
    """`load_read_only_seat`, asked of the server again where it says read-only (`SeatMemory.fetch`), so a person just
    made a member writes at once. An unanswered question leaves the mark standing."""
    try:
        memory = find_seat_memory(token)
        return memory.fetch() if memory is not None else None
    except Exception:  # noqa: BLE001 -- see the module docstring
        return None


def get_remembered_seat(token: str | None = None) -> SeatMark | None:
    """The mark as this process remembers it (`SeatMemory.get_seat`): no disk and no server on this thread, so a
    `log()` may ask. None for a key it has not read yet."""
    try:
        memory = find_seat_memory(token)
        return memory.get_seat() if memory is not None else None
    except Exception:  # noqa: BLE001 -- see the module docstring
        return None


def check_login_seat(config: Path, find_token: Callable[[], str | None]) -> None:
    """The service held a chat back by the mark of the login in `config`: asked again once its answer is old."""
    get_seat_memory(config, None, find_token).get_seat()


def warn_nothing_recorded(seat: SeatMark) -> None:
    """One line a process, for a script whose run or writes are not recorded."""
    global _has_warned
    if not _has_warned:
        _has_warned = True
        safe_warn.warn(f"probe: nothing is recorded: {seat.message} Your code runs as usual.")


def find_seat_memory(token: str | None) -> SeatMemory | None:
    """What this process remembers of `token`'s seat. None: a key no mark holds back ("", or a team key in the
    environment, which outranks the login)."""
    from ..settings import SERVICE_TOKEN_ENV, read_env_token

    if token is None:
        token = read_env_token(os.environ)
        if token is None and os.environ.get(SERVICE_TOKEN_ENV):
            return None
    if token == "":
        return None
    return get_seat_memory(_get_config(), token, _load_login_token if token is None else lambda: token)


def _load_login_token() -> str | None:
    from ..settings import load_context

    return load_context().get("token")


def _get_config() -> Path:
    from ..settings import config_path

    return config_path()


def get_seat_mode(mode: Mode, token: str | None) -> Mode:
    """`mode`, or disabled (said once) for a read-only person's login, whose runs Probe would refuse. A step hook may
    ask this at every step: the server and the file are read the first time only, then `get_remembered_seat`."""
    from ..settings import Mode

    if mode is Mode.DISABLED:
        return mode
    memory = find_seat_memory(token)
    is_known = memory is None or memory.was_fetched
    seat = get_remembered_seat(token) if is_known else fetch_read_only_seat(token)
    if seat is None:
        return mode
    warn_nothing_recorded(seat)
    return Mode.DISABLED
