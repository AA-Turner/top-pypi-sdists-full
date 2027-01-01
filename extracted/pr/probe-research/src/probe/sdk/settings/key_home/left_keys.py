"""A sign-in that moves a context to another server: which saved keys stay behind (`../DESIGN.md`, "A key goes home")."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING

from probe.foundation.machine_slot import (
    BASE_URL_KEY,
    KEY_FIELDS,
    PERSON_MCP_TOKEN_KEY,
    SLOT_FIELDS,
    TOKEN_KEY,
    SignInPlace,
    choose_sign_in_place,
    has_other_machine_key,
    is_known_self_hosted,
    is_self_hosted_key,
    is_shared_home,
    pick_machine_credentials,
)

from .key_home import get_saved_server

if TYPE_CHECKING:
    from ..settings import Settings

#: What a context holds that is good at one server only.
_SERVER_FIELDS = (*KEY_FIELDS, "hmac_secret", PERSON_MCP_TOKEN_KEY)
#: `_SERVER_FIELDS` as `describe_left_keys` names them; the mark beside a read-only key has no name of its own.
_NAMES = {TOKEN_KEY: "sign-in", "mcp_token": "read-only key", "service_token": "team key", "ingest_token": "capture key",
          "companion_token": "daemon key", "hmac_secret": "signing secret"}


#: What each server a sign-in moved to said when this process last asked it: is it self-hosted? No usable answer is no,
#: for that sign-in only: the next one asks again, or a server that was out of reach once would be sent the old keys.
_said_self_hosted: dict[str, bool] = {}


def check_move(base_url: str, name: str | None = None, *, key: str | None = None) -> None:
    """Before a sign-in at `base_url` asks for its approval, where that changes the address: ask a server that is not
    ours, once, what it is; RosError when the save in context `name` would be refused (`refuse_shared_home`). `key`: the
    sign-in key it saves, "" while nobody knows it, None when it saves none."""
    from ..deployment import update_deployment
    from ..device_identity import device_file
    from ..hosted import is_same_service
    from ..machine_key import KeyAnswer, fetch_key_answer
    from ..settings import (
        current_context_name, ensure_this_device_id, get_this_device_id, load_raw_context, normalize_endpoint)

    name = name or current_context_name()
    context = load_raw_context(name)
    home, server = get_saved_server(context), normalize_endpoint(base_url)
    if is_same_service(home, base_url):
        return
    if not _said_self_hosted.get(server):
        said = update_deployment(base_url)  # one of ours is never asked
        _said_self_hosted[server] = said is not None and said.is_self_hosted
    device_id = get_this_device_id() if key is None else ensure_this_device_id()
    place = None if key is None else SignInPlace.TOP_LEVEL
    if key is not None and is_key_move(context, base_url):
        is_shared = bool(device_id) and is_shared_home(device_file(), device_id)
        place = choose_sign_in_place(context, device_id, key, is_shared=is_shared)
        if place is SignInPlace.ASK and fetch_key_answer(home, str(context[TOKEN_KEY])) is KeyAnswer.OTHER_MACHINE:
            place = SignInPlace.SLOT
    refuse_shared_home(context, device_id, base_url, name, place)


def refuse_shared_home(context: Mapping, device_id: str | None, base_url: str | None, name: str,
                       place: SignInPlace | None = None) -> None:
    """RosError when the new address would send a key another computer on this home has here, or may have, to the new
    server. `place`: where a sign-in's key goes; None when none is saved, and then only keys that stay behind count."""
    from ... import errors
    from ..hosted import is_same_service

    home, is_move = get_saved_server(context), is_key_move(context, base_url)
    if not base_url or is_same_service(home, base_url):
        return
    if (has_other_machine_key(context, device_id) and (place or is_move)
            or place is SignInPlace.SLOT and context.get(TOKEN_KEY) and is_move):
        raise errors.RosError(f"another computer on this home is signed in to {home} in context {name!r}: sign in to "
                              f"{base_url} in a context of its own: the person types `probe login --context <name>` in a "
                              "terminal (it waits while its link is open, and an agent can't show its link)")


def is_key_move(context: Mapping, base_url: str | None) -> bool:
    """Do `context`'s keys stay behind when its address becomes `base_url`? Only at another service, and only when one
    of the two said it is self-hosted: silence, a refusal or a web page is a proxy, or a server that is down."""
    from ..hosted import is_same_service
    from ..settings import normalize_endpoint

    home = get_saved_server(context)
    if not base_url or is_same_service(home, base_url):
        return False
    said = _said_self_hosted.get(normalize_endpoint(base_url))
    return is_known_self_hosted(home) or (is_known_self_hosted(base_url) if said is None else said)


def find_left_keys(context: Mapping, base_url: str | None) -> list[str]:
    """The fields of `context` that stay behind when its address becomes `base_url`: every key in a move
    (`is_key_move`), else at another service only one tagged as a self-hosted server's."""
    from ..hosted import is_same_service

    if not base_url or is_same_service(get_saved_server(context), base_url):
        return []
    is_move = is_key_move(context, base_url)
    return [field for field in _SERVER_FIELDS if (key := context.get(field)) and (is_move or is_self_hosted_key(key))]


def leave_keys_behind(context: Mapping, updates: Mapping, device_id: str | None, name: str,
                      place: SignInPlace | None = None) -> dict:
    """`updates` for a save, plus what clears the keys `context` (as stored) leaves behind; `refuse_shared_home`."""
    base_url = updates.get(BASE_URL_KEY)
    refuse_shared_home(context, device_id, base_url, name, place)
    left = find_left_keys(pick_machine_credentials(context, device_id), base_url)
    records = SLOT_FIELDS if TOKEN_KEY in left else ()  # they go with their key
    return {**dict.fromkeys((*records, *left)), **updates}


def get_release_server(context: Mapping, base_url: str) -> str:
    """Where a sign-in at `base_url` gives back the keys `context` held before it: the server they are for, by the
    name the context has for it, else by the sign-in's when that is the same service."""
    is_named = context.get(BASE_URL_KEY) or is_key_move(context, base_url)
    return get_saved_server(context) if is_named else base_url


def drop_left_keys(settings: "Settings", context: Mapping) -> None:
    """Take out of `settings`, in place, the keys `resolve` read from `context` that its address leaves behind."""
    for field in find_left_keys(context, settings.base_url):
        if hasattr(settings, field) and getattr(settings, field) == context[field]:
            setattr(settings, field, None)


def describe_left_keys(left: Iterable[str], context: Mapping, base_url: str) -> list[str]:
    """What a person is told of the keys that stayed behind; [] for none."""
    from ..hosted import remove_url_login

    names = [_NAMES[field] for field in left if field in _NAMES]
    if not names:
        return []
    home = remove_url_login(get_saved_server(context)) or "the server before"
    return [f"! left behind, not sent to {remove_url_login(base_url) or 'the new server'}: the {', '.join(names)} saved "
            f"for {home}"]
