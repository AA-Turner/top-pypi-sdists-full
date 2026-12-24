"""The command that sends what a run left in its outbox, as its messages print it: with the run's own key."""

from __future__ import annotations

import os
import shlex
from typing import Any

from probe.sdk.delivery.outbox.waiter.incomplete import get_recovery_server


def render_drain_command(client: Any, run_ref: str) -> str:
    """`probe outbox drain --run RUN` for ``client``'s run, with what a fresh shell needs before it: the outbox a
    variable moved, a server that is not the default one, and `PROBE_TOKEN` unless the login stored here made the
    writes. Never the key itself."""
    from probe.sdk.delivery.outbox.drain.credentials import CredentialSource

    journal = client.journal
    words = []
    if os.environ.get("PROBE_OUTBOX_DIR"):
        words.append(f"PROBE_OUTBOX_DIR={shlex.quote(str(journal.outbox_root))}")
    server = get_recovery_server(client.settings.base_url)
    if server is not None:
        words.append(f"PROBE_BASE_URL={server}")
    stamp = (journal.context or {}).get("principal") or {}
    if stamp.get("source") != CredentialSource.CONFIG:
        words.append("PROBE_TOKEN=<its key>")
    return " ".join([*words, "probe outbox drain --run", str(run_ref)])
