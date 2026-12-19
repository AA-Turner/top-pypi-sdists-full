"""The writer rule's pure half (F1 D22, D28): where a sign-in's key goes and what a sign-out leaves. `settings.py`
reads, locks and writes the file; these only change a context dict. Stdlib only."""

from __future__ import annotations

import enum
from collections.abc import Mapping

from .machine_slot import (
    MACHINES_KEY,
    SLOT_FIELDS,
    TOKEN_DEVICE_KEY,
    TOKEN_KEY,
    KeyPlace,
    find_key_place,
    get_slot,
    is_machine_marked,
)


class SignInPlace(str, enum.Enum):
    """Where a sign-in on this computer stores its key."""

    SLOT = "slot"
    TOP_LEVEL = "top_level"
    #: The top-level is an unclaimed machine key: one `GET /v1/me` with it and this id decides (200: top-level).
    ASK = "ask"


def choose_sign_in_place(context: Mapping, device_id: str | None, key: str, *, is_shared: bool) -> SignInPlace:
    """This id's slot when it has one; the top-level when it is empty, the same key or this computer's; a slot for
    another computer's. Unknown owner: a slot on a shared home, the top-level for a legacy unmarked key, else ASK."""
    if not device_id:
        return SignInPlace.TOP_LEVEL  # no id: nothing to key a slot by, and the server cannot bind one
    if get_slot(context, device_id) is not None:
        return SignInPlace.SLOT
    top = context.get(TOKEN_KEY)
    if not isinstance(top, str) or not top.strip() or top.strip() == key.strip():
        return SignInPlace.TOP_LEVEL
    owner = context.get(TOKEN_DEVICE_KEY)
    if owner:
        return SignInPlace.TOP_LEVEL if owner == device_id else SignInPlace.SLOT
    if is_shared:
        return SignInPlace.SLOT
    return SignInPlace.ASK if is_machine_marked(context) else SignInPlace.TOP_LEVEL


def write_sign_in(context: Mapping, device_id: str | None, key: str, updates: Mapping,
                  place: SignInPlace) -> dict:
    """`context` with `key` and `updates` saved at `place` (ASK reads as a slot). A None value removes a field.
    In a slot only the `SLOT_FIELDS` go there; the rest stays shared."""
    changed = dict(context)
    if place is SignInPlace.TOP_LEVEL or not device_id:
        is_same_key = changed.get(TOKEN_KEY) == key
        _merge(changed, {**updates, TOKEN_KEY: key})
        if not is_same_key:  # a new key signed in here is this computer's (D23); the same key keeps its owner
            _merge(changed, {TOKEN_DEVICE_KEY: device_id or None})
        return changed
    machines = dict(changed.get(MACHINES_KEY) or {})
    slot = get_slot(changed, device_id) or {}
    if slot.get(TOKEN_KEY) != key:
        slot = {}  # a new key: the old key's records go with it
    _merge(slot, {**{field: updates[field] for field in SLOT_FIELDS if field in updates}, TOKEN_KEY: key})
    machines[device_id] = slot
    _merge(changed, {name: value for name, value in updates.items() if name not in SLOT_FIELDS})
    changed[MACHINES_KEY] = machines
    return changed


def update_context(context: Mapping, device_id: str | None, updates: Mapping) -> dict:
    """`context` with `updates` merged, a None value removing a field (`save_context`). A key's own records
    (`SLOT_FIELDS`) go to this computer's key: its slot, else the top-level key when this computer reads it (a new
    one there loses the old owner, D23). When the top-level key is another computer's, a new key takes a slot and
    the rest (a clear included) is dropped: never written over another computer's key."""
    changed = dict(context)
    _merge(changed, {name: value for name, value in updates.items() if name not in SLOT_FIELDS})
    own = {name: value for name, value in updates.items() if name in SLOT_FIELDS}
    if not own:
        return changed
    place = find_key_place(context, device_id)
    if place is KeyPlace.SLOT:
        slot = get_slot(context, device_id) or {}
        _merge(slot, own)
        machines = {name: other for name, other in context[MACHINES_KEY].items() if name != device_id}
        if slot.get(TOKEN_KEY):  # a None key clears this computer's slot
            machines[device_id] = slot
        changed[MACHINES_KEY] = machines
        if not machines:
            changed.pop(MACHINES_KEY)
        return changed
    top = context.get(TOKEN_KEY)
    if place is KeyPlace.NONE and isinstance(top, str) and top.strip():  # another computer's top-level key
        key = own.get(TOKEN_KEY)
        return write_sign_in(changed, device_id, key, own, SignInPlace.SLOT) if key and device_id else changed
    if TOKEN_KEY in own and own[TOKEN_KEY] != top and TOKEN_DEVICE_KEY not in updates:
        own[TOKEN_DEVICE_KEY] = None  # a key written past `save_machine_sign_in`: its owner is unknown
    _merge(changed, own)
    return changed


def remove_sign_in(context: Mapping, device_id: str | None) -> dict:
    """`context` with this computer's key gone (its slot, or the top-level key when that is what it reads). `{}`
    when no computer's key is left: the context goes as before (D28)."""
    changed = dict(context)
    place = find_key_place(changed, device_id)
    if place is KeyPlace.SLOT:
        machines = {name: slot for name, slot in (changed.get(MACHINES_KEY) or {}).items() if name != device_id}
        changed[MACHINES_KEY] = machines
    elif place is KeyPlace.TOP_LEVEL:
        for field in (*SLOT_FIELDS, TOKEN_DEVICE_KEY):
            changed.pop(field, None)
    machines = changed.get(MACHINES_KEY)
    if isinstance(machines, Mapping) and not machines:
        changed.pop(MACHINES_KEY)
    has_slot_key = isinstance(machines, Mapping) and any(
        isinstance(slot, Mapping) and slot.get(TOKEN_KEY) for slot in machines.values())
    return changed if changed.get(TOKEN_KEY) or has_slot_key else {}


def remove_owned_key(context: Mapping, device_id: str | None, token: str) -> dict:
    """`context` without `token` where it is this computer's own: its slot holding that key, or the top-level key
    machine-marked as this computer's. Nothing else changes and the context never empties: the shared keys stay for
    the other computers on the home (F1 N-D8). A key that is not where it was planned is left alone, so a config
    changed since the plan never loses a key the plan did not name."""
    changed = dict(context)
    slot = get_slot(changed, device_id)
    if slot is not None and str(slot.get(TOKEN_KEY)).strip() == token:
        machines = {name: value for name, value in (changed.get(MACHINES_KEY) or {}).items() if name != device_id}
        if machines:
            changed[MACHINES_KEY] = machines
        else:
            changed.pop(MACHINES_KEY, None)
    elif (device_id and str(changed.get(TOKEN_KEY) or "").strip() == token and is_machine_marked(changed)
          and changed.get(TOKEN_DEVICE_KEY) == device_id):
        for field in (*SLOT_FIELDS, TOKEN_DEVICE_KEY):
            changed.pop(field, None)
    return changed


def _merge(target: dict, updates: Mapping) -> None:
    for name, value in updates.items():
        if value is None:
            target.pop(name, None)
        else:
            target[name] = value
