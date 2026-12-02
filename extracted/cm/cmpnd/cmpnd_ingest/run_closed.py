"""Serve's answer to a producer's write to a run that settled or is paused.

The progress, record and checkpoint routes answer a write to such a run 409 with a
``code`` and the run's ``status`` (docs/ingest-protocol.md, "A run that is no longer
open answers 409"). A cancel settles a run while its producer's last batch is in
flight, so a cancelled run's last send meets this answer in the normal course. The
producer stops sending the run progress and record rows, retries nothing, and logs at
INFO. The settling write is not refused this way and still lands.

The record route also answers a sequence gap 409, with ``expected_sequence`` and no
``code``, so a reader tells the two apart by the code.
"""

from __future__ import annotations

import httpx

# The codes serve gives a progress, record or checkpoint write to a run that settled
# or is paused.
RUN_CLOSED_CODES = frozenset({"run_settled", "run_paused"})


def closed_run_status(response: httpx.Response) -> str | None:
    """The run's status when serve answered that the run settled or is paused, else None."""
    if response.status_code != 409:
        return None
    try:
        body = response.json()
    except ValueError:
        return None
    if not isinstance(body, dict):
        return None
    code = body.get("code")
    # Only a string can be one of the codes; a list or a dict is not, and is unhashable.
    if not isinstance(code, str) or code not in RUN_CLOSED_CODES:
        return None
    status = body.get("status")
    return status if isinstance(status, str) and status else code
