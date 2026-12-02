"""``cmpnd.retry`` **is** :mod:`cmpnd_ingest.retry`.

The client half of the platform's retryable-error contract lives with the
transport it serves, in the `cmpnd_ingest` package. See
`cmpnd/exporter_http.py` for why the alias is a ``sys.modules`` rebinding rather
than a re-export.

``cmpnd.optimization`` imports this module for the optimize poll's retry policy,
which is how the one policy stays one policy across both loops.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cmpnd_ingest.retry import BUDGET_SECONDS as BUDGET_SECONDS
    from cmpnd_ingest.retry import MAX_ATTEMPTS as MAX_ATTEMPTS
    from cmpnd_ingest.retry import MAX_DELAY_SECONDS as MAX_DELAY_SECONDS
    from cmpnd_ingest.retry import RETRYABLE_STATUSES as RETRYABLE_STATUSES
    from cmpnd_ingest.retry import TransientTally as TransientTally
    from cmpnd_ingest.retry import delay_for as delay_for
    from cmpnd_ingest.retry import is_retryable as is_retryable
    from cmpnd_ingest.retry import never_left_the_client as never_left_the_client
    from cmpnd_ingest.retry import retry_after_seconds as retry_after_seconds
    from cmpnd_ingest.retry import signalled_retryable as signalled_retryable
else:
    import sys

    from cmpnd_ingest import retry as _impl

    sys.modules[__name__] = _impl
