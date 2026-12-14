"""KeyAccounts: a sandboxed caller's `api.call` goes out only with a key of the team this machine is signed
in to (N1, Richard's Q5 = its Recommendation B), so a sandbox cannot copy what it reads into a stranger's
account through the one host it can still reach. A machine with no login sends any key (as before)."""

from __future__ import annotations

import hashlib
import threading
import time
from collections.abc import Callable

#: Q5's rule, in one place: False sends any key from a sandbox, as an unsandboxed job may (Q5's option A).
SHOULD_MATCH_MACHINE_TEAM = True
#: A key's team, as `/v1/me` answered, is kept this long (one check per new key); a key the API refused, less.
KNOWN_S = 3600.0
REFUSED_S = 60.0
#: The machine login's team is read again after this (a sign-in to another team).
MACHINE_S = 300.0
#: Keys remembered, at most (the oldest goes first).
MAX_KEYS = 256
#: One `/v1/me`, at most.
ME_TIMEOUT_S = 10.0
REFUSAL = ("a job in a sandbox sends to Probe only with a key of the team this computer is signed in to "
           "(sign this computer in to that team, or run the job outside the sandbox)")
UNCHECKED = "the Probe service could not check this job's key with Probe yet; it is sent once it can"
#: `fetch_team(base_url, key)`: `(team, status)`; team None: refused (`status` 401/403) or unknown now (a blip).
FetchTeam = Callable[[str, str], "tuple[str | None, int | None]"]


class KeyAccounts:
    """`check(headers)`: None when a sandboxed call to the API may go with the key it carries, else why not.
    Blocking (`/v1/me` once per new key): a relay thread."""

    def __init__(self, *, fetch_team: FetchTeam | None = None,
                 get_machine_login: Callable[[], "tuple[str | None, str]"] | None = None) -> None:
        self._fetch_team = fetch_team or fetch_team_of_key
        self._get_machine_login = get_machine_login or get_machine_login_of_config
        self._lock = threading.Lock()
        #: sha256 of (base url, key) -> (team or None for refused, until).
        self._teams: dict[str, tuple[str | None, float]] = {}
        self._machine: tuple[str, str, float] | None = None  # (login's digest, team or "" refused, until)

    def check(self, headers: list) -> str | None:
        if not SHOULD_MATCH_MACHINE_TEAM:
            return None
        keys = {value.partition(" ")[2].strip() for name, value in headers if name.lower() == "authorization"}
        if any(name.lower() == "cookie" for name, _ in headers):
            return REFUSAL  # a session cookie is a key too, and the SDK sends none
        if len(keys) > 1 or "" in keys:
            return REFUSAL
        if not keys:
            return None  # sends as nobody: the API refuses what needs a key
        machine_token, machine_base = self._get_machine_login()
        if not machine_token:
            return None  # this machine has no login: any key (Q5 B)
        machine_team = self._get_machine_team(machine_token, machine_base)
        if machine_team is None:
            return UNCHECKED
        if not machine_team:
            return None  # Probe answered 401 to this machine's login: no login (a sandbox cannot cause that)
        (key,) = keys
        if key == machine_token:
            return None
        # Asked of the machine login's own API: a key of another deployment is no key of this team there.
        team, is_known = self._get_team(machine_base, key)
        if not is_known:
            return UNCHECKED
        return None if team == machine_team else REFUSAL

    def _get_machine_team(self, token: str, base_url: str) -> str | None:
        """The login's team; "" when Probe refused the login; None when unknown now."""
        digest = _get_key_digest(base_url, token)
        with self._lock:
            if self._machine is not None and self._machine[0] == digest and self._machine[2] > time.monotonic():
                return self._machine[1]
        team, status = self._fetch_team(base_url, token)
        if status == 401:
            team = ""  # only a 401 says the login is gone; a 403 may be a proxy's (unknown now: wait)
        if team is not None:
            with self._lock:
                self._machine = (digest, team, time.monotonic() + MACHINE_S)
        return team

    def _get_team(self, base_url: str, key: str) -> tuple[str | None, bool]:
        """`(team, is_known)`: a refused key is known, with no team."""
        digest = _get_key_digest(base_url, key)
        with self._lock:
            seen = self._teams.get(digest)
            if seen is not None and seen[1] > time.monotonic():
                return seen[0], True
        team, status = self._fetch_team(base_url, key)
        if team is None and status not in (401, 403):
            return None, False
        with self._lock:
            self._teams.pop(digest, None)
            self._teams[digest] = (team, time.monotonic() + (KNOWN_S if team is not None else REFUSED_S))
            while len(self._teams) > MAX_KEYS:
                self._teams.pop(next(iter(self._teams)))
        return team, True


def _get_key_digest(base_url: str, key: str) -> str:
    return hashlib.sha256(f"{base_url}\n{key}".encode()).hexdigest()


#: A read-only team API key (`PROBE_SERVICE_TOKEN`): `/v1/me` never names its team.
TEAM_KEY_PREFIX = "probe_svc_"


def get_machine_login_of_config() -> tuple[str | None, str]:
    """This service's stored login, from its own config only (never an env key): `(key or None, its API)`.
    The sign-in's own key, never a read-only team key (`probe_svc_`, which `/v1/me` does not answer): a
    machine holding only that has no login here."""
    from probe.sdk.settings.settings import resolve

    try:
        settings = resolve(env={})
        token = settings.token or None
        if token and token.startswith(TEAM_KEY_PREFIX):
            token = None  # a team key stored as the login (`/v1/me` answers it 403): no sign-in here
        return token, settings.base_url
    except Exception:  # noqa: BLE001 -- an unreadable config is no login
        return None, ""


def fetch_team_of_key(base_url: str, key: str) -> tuple[str | None, int | None]:
    """`GET /v1/me` with `key`, with this service's own network settings: `(customer_id or None, status)`;
    status None when nothing answered."""
    import httpx

    from ..methods import get_network_env
    from .upstream import make_client

    try:
        # The relay's own proxies and CAs (H-2): the check reaches the API as the call it vouches for would.
        with make_client(get_network_env(), limits=httpx.Limits(max_connections=1)) as client:
            response = client.get(f"{base_url.rstrip('/')}/v1/me", headers={"Authorization": f"Bearer {key}"},
                                  timeout=ME_TIMEOUT_S)
    except httpx.HTTPError:
        return None, None
    try:
        team = response.json().get("customer_id") if response.status_code == 200 else None
    except (ValueError, AttributeError):
        team = None
    return (team if isinstance(team, str) and team else None), response.status_code
