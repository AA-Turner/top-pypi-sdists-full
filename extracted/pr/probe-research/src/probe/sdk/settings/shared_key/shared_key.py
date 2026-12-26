"""The contexts on this computer that hold one key: a sign-in gives them all the new one, a sign-out of one keeps
it for the rest. Rules: ../DESIGN.md ("One key, several contexts")."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from ....foundation.machine_slot import (
    TOKEN_DEVICE_KEY,
    TOKEN_KEY,
    SignInPlace,
    choose_sign_in_place,
    get_slot,
    pick_machine_credentials,
    write_sign_in,
)
from ..hosted import is_same_service
from ..machine_key import (
    MACHINE_TOKEN_KIND,
    TOKEN_KIND_KEY,
    TOKEN_SHA256_KEY,
    KeyAnswer,
    fetch_key_answer,
    has_machine_key,
)

_IDENTITY_KEY = "identity"
#: (customer_id, user_id): one person in one team.
Account = tuple[str, str]


def find_contexts_with_key(token: str | None, base_url: str | None, *, skip: str) -> list[str]:
    """The contexts other than `skip` where this computer reads `token`, for the server at `base_url`."""
    from ..settings import get_this_device_id

    if not token:
        return []
    device_id = get_this_device_id()
    return [name for name, context in _load_contexts().items()
            if name != skip and pick_machine_credentials(context, device_id).get(TOKEN_KEY) == token
            and is_same_service(_get_base_url(context), _get_base_url({"base_url": base_url}))]


def describe_key_users(names: list[str]) -> str:
    """`context second still uses it`, `contexts second and third still use it`."""
    if len(names) == 1:
        return f"context {names[0]} still uses it"
    return f"contexts {' and '.join(names)} still use it"


@dataclass
class KeyHandover:
    """One sign-in's new key on its way to the other contexts whose key it replaced. `prepare` runs before the config
    lock (it may ask the server), `apply` under it, in the sign-in's own save."""

    signed_in_name: str
    device_id: str
    key: str
    base_url: str
    is_shared_home: bool
    #: The new key's mark, and whose it is when the sign-in says.
    records: dict = field(default_factory=dict)
    account: Account | None = None
    #: The key each other context held when this sign-in looked. Another one since: a sign-in newer than this one.
    seen: dict[str, str] = field(default_factory=dict)
    #: What the server said of each key with no known owner.
    answers: dict[str, KeyAnswer] = field(default_factory=dict)

    @classmethod
    def prepare(cls, name: str, device_id: str | None, key: str, updates: Mapping, *, is_shared_home: bool,
                is_minted_here: bool) -> KeyHandover | None:
        """None when the key was not minted here (a pasted one) or no other context could hold the old one."""
        if not device_id or not (is_minted_here or updates.get(TOKEN_KIND_KEY) == MACHINE_TOKEN_KIND):
            return None
        contexts = _load_contexts()
        signed_in = contexts.get(name) or {}
        mine = pick_machine_credentials(signed_in, device_id)
        handover = cls(name, device_id, key, str(updates.get("base_url") or _get_base_url(signed_in)),
                       is_shared_home=is_shared_home,
                       records={field: updates.get(field) for field in (TOKEN_KIND_KEY, TOKEN_SHA256_KEY, _IDENTITY_KEY)})
        if mine.get(TOKEN_KEY) not in (None, "", key):
            _keep_account(mine)
        candidates = {other: handover._load_candidate(context) for other, context in contexts.items() if other != name}
        others = {other: candidate for other, candidate in candidates.items() if candidate is not None}
        if not others:
            return None
        handover.account = _get_account({**mine, **updates, TOKEN_KEY: key}) or _fetch_account(
            handover.base_url, key)
        for other, candidate in others.items():
            if handover._is_replaced(candidate):
                handover.seen[other] = candidate[TOKEN_KEY]
                handover._ask_about(contexts[other])
                _keep_account(candidate)
        return handover

    def apply(self, contexts: dict) -> None:
        """Give the new key to every other context whose key it replaced."""
        for name, seen_key in self.seen.items():
            context = contexts.get(name)
            mine = self._load_candidate(context)
            if mine is None or mine[TOKEN_KEY] != seen_key or not self._is_replaced(mine):
                continue
            place = choose_sign_in_place(context, self.device_id, self.key, is_shared=self.is_shared_home)
            if _has_unknown_owner(context, self.device_id):
                answer = self.answers.get(mine[TOKEN_KEY], KeyAnswer.NO_ANSWER)
                if answer is KeyAnswer.OTHER_MACHINE:
                    continue
                if place is SignInPlace.ASK and answer is not KeyAnswer.NO_ANSWER:
                    place = SignInPlace.TOP_LEVEL
            if self.is_shared_home and self.records.get(TOKEN_KIND_KEY) != MACHINE_TOKEN_KIND:
                place = SignInPlace.SLOT  # unmarked at the top level, every computer on this home would read it
            contexts[name] = write_sign_in(context, self.device_id, self.key, self._make_records(mine), place)

    def _load_candidate(self, context: object) -> dict | None:
        """The context as this computer reads it, when it holds a key for this server that the sign-in may have
        replaced: this computer's machine key, or the new key itself before its mark (upgraded in place). The
        server keeps any other key live (a pasted one)."""
        if not isinstance(context, Mapping):
            return None
        mine = pick_machine_credentials(context, self.device_id)
        token = mine.get(TOKEN_KEY)
        if not token or not is_same_service(_get_base_url(mine), self.base_url):
            return None
        return mine if has_machine_key(mine) or token == self.key else None

    def _is_replaced(self, mine: Mapping) -> bool:
        """Is it the same person and team? Then the server revoked it: a computer has one key for them. Not known
        whose it is: left alone."""
        return mine[TOKEN_KEY] == self.key or (self.account is not None and _get_account(mine) == self.account)

    def _make_records(self, mine: Mapping) -> dict:
        identity = self.records.get(_IDENTITY_KEY)
        if identity is None and mine[TOKEN_KEY] == self.key:
            identity = mine.get(_IDENTITY_KEY)
        elif identity is None and self.account is not None:
            identity = {"fingerprint": _get_fingerprint(self.key), "customer_id": self.account[0],
                        "user_id": self.account[1]}
        return {**self.records, _IDENTITY_KEY: identity}

    def _ask_about(self, context: Mapping) -> None:
        """A key with no known owner may be another computer's: ask the server it was saved for."""
        token = str(context.get(TOKEN_KEY) or "")
        if token != self.key and _has_unknown_owner(context, self.device_id) and token not in self.answers:
            self.answers[token] = fetch_key_answer(_get_base_url(context), token)


def _load_contexts() -> dict[str, dict]:
    from ..settings import CONTEXTS_KEY, load_file

    contexts = load_file().get(CONTEXTS_KEY)
    found = contexts.items() if isinstance(contexts, dict) else ()
    return {name: context for name, context in found if isinstance(context, dict)}


def _get_base_url(context: Mapping) -> str:
    from ..settings import DEFAULT_BASE_URL

    return str(context.get("base_url") or DEFAULT_BASE_URL)


def _has_unknown_owner(context: Mapping, device_id: str) -> bool:
    """A machine-marked top-level key read here with no `token_device` (an older CLI's save)."""
    return has_machine_key(context) and not context.get(TOKEN_DEVICE_KEY) and get_slot(context, device_id) is None


def _get_fingerprint(token: str) -> str | None:
    from ...delivery.outbox.drain.credentials import credential_fingerprint

    return credential_fingerprint(token, None)


def _get_account(context: Mapping) -> Account | None:
    """Whose key the context holds: as its sign-in recorded it, else as this computer did when a job used it."""
    from ...delivery.outbox.drain.accounts import recorded_account

    fingerprint = _get_fingerprint(context[TOKEN_KEY])
    identity = context.get(_IDENTITY_KEY)
    if isinstance(identity, Mapping) and identity.get("fingerprint") == fingerprint and identity.get(
            "customer_id") and identity.get("user_id"):
        return str(identity["customer_id"]), str(identity["user_id"])
    return recorded_account(fingerprint)


def _fetch_account(base_url: str, token: str) -> Account | None:
    """Whose the new key is, asked once; None without an answer (no other context gets it then)."""
    from ...delivery.outbox.drain.credentials import _identity_of
    from ..settings import Settings

    try:
        return _identity_of(Settings(base_url=base_url, token=token))
    except Exception:  # noqa: BLE001 -- the sign-in itself is saved either way
        return None


def _keep_account(mine: Mapping) -> None:
    """Note whose the replaced key was, as this computer's login there: its waiting writes, and a job holding a copy
    of it in PROBE_TOKEN, go on with the new key."""
    from ...delivery.outbox.drain.accounts import record_account

    record_account(_get_fingerprint(mine[TOKEN_KEY]), _get_account(mine), login_of=_get_base_url(mine))
