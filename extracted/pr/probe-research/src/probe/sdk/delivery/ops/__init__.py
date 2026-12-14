"""ops: what a queued write is and how each kind is sent. The names a caller above the drain builds
ops from are served here, loaded on first use."""

from __future__ import annotations

import importlib

#: Public name -> the piece that defines it.
_HOMES = {
    "ChangeKind": "probe.sdk.delivery.ops.op_handlers.note_change",
    "NoteChange": "probe.sdk.delivery.ops.op_handlers.note_change",
    "split_change": "probe.sdk.delivery.ops.op_handlers.note_change",
    "refuse_scrubbed": "probe.sdk.delivery.ops.op_handlers.note_change",
    "get_stored_form": "probe.sdk.delivery.ops.op_handlers.note_change",
    "get_replace_route": "probe.sdk.delivery.ops.op_handlers.note_change",
    "put_zip": "probe.sdk.delivery.ops.op_handlers.diagnostic_bundle",
    "get_create_route": "probe.sdk.delivery.ops.op_handlers.sub_note_change",
    "TagChange": "probe.sdk.delivery.ops.op_handlers.tag_change",
    "TAG_CHANGE_FIELD": "probe.sdk.delivery.ops.op_handlers.tag_change",
    "make_page_checkout": "probe.sdk.delivery.ops.op_handlers.page_push",
    "is_page_checkout": "probe.sdk.delivery.ops.op_handlers.page_push",
    "get_tag_route": "probe.sdk.delivery.ops.op_handlers.tag_change",
}
__all__ = list(_HOMES)


def __getattr__(name: str):
    home = _HOMES.get(name)
    if home is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return getattr(importlib.import_module(home), name)
