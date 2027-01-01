"""``reflect ask search`` reads the ask ledger (agent/dashboard/ask_search.py).

``reflect ask update``: post a track update onto a voice ask.

The ask's id is the ``ask_id:`` of the directive the track was sent
from a /voice ask. The update goes to the append-only log read by the
dashboard (agent/lib/ask_updates.py).
"""
from __future__ import annotations

import os
import sys

from agent.lib import ask_updates


def cmd_ask_update(ask_id: str, text: str) -> int:
    """Post the update; 0 when posted, 3 when refused (and why)."""
    track = os.environ.get("REFLECT_TRACK", "")
    instance = os.environ.get("REFLECT_INSTANCE", "") or None
    if instance is not None and instance.isdigit():
        instance = int(instance)
    try:
        row = ask_updates.post_update(ask_id, text, track=track,
                                      instance=instance)
    except ask_updates.Refused as exc:
        print(f"Not posted: {exc}", file=sys.stderr)
        return 3
    try:  # a push failure never fails the post
        from agent.lib import push_notifier  # noqa: PLC0415
        push_notifier.notify_ask_update(row)
    except Exception as exc:  # noqa: BLE001
        print(f"(push not sent: {type(exc).__name__})", file=sys.stderr)
    print(f"Posted track update {row['id']} on ask {row['ask_id']} "
          f"as {row['track'] or 'unknown track'}.")
    return 0


def cmd_ask_search(terms, ids, since, until, kind, limit, max_chars,
                   as_json) -> int:
    """Print the matches; 0 found, 1 nothing matched or an id is unknown,
    2 a wrong argument or no ledger."""
    from agent.dashboard import ask_search  # noqa: PLC0415
    try:
        result = ask_search.search(
            terms, ids, since=since, until=until, kind=kind,
            limit=limit, max_chars=max_chars)
    except ask_search.BadRequest as exc:
        print(f"reflect ask search: {exc}", file=sys.stderr)
        return 2
    print(ask_search.as_json(result) if as_json else ask_search.as_text(result))
    return result["code"]
