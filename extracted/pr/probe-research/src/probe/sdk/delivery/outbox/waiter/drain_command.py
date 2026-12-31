"""The command that sends what a run left in its outbox, as its messages print it: with the run's own key."""

from __future__ import annotations

import os
import shlex
from typing import Any

from probe.sdk.delivery.outbox.waiter.incomplete import get_recovery_server


def render_drain_command(client: Any, run_ref: str) -> str:
    """`probe outbox drain --run RUN` for ``client``'s run, with what a fresh shell needs before it: the outbox a
    variable moved, a server that is not the default one, and the variables of the keys it had for itself (none when the
    login stored here made the writes). Never a key itself."""
    from probe.sdk.delivery.outbox.drain.credentials import get_own_key_variables, render_job_key

    journal = client.journal
    words = []
    if os.environ.get("PROBE_OUTBOX_DIR"):
        words.append(f"PROBE_OUTBOX_DIR={shlex.quote(str(journal.outbox_root))}")
    server = get_recovery_server(client.settings.base_url)
    if server is not None:
        words.append(f"PROBE_BASE_URL={server}")
    if own := get_own_key_variables((journal.context or {}).get("principal")):
        words.append(render_job_key(own))
    return " ".join([*words, "probe outbox drain --run", str(run_ref)])
