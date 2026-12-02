"""``cmpnd.exporter_http`` **is** :mod:`cmpnd_ingest.exporter_http`.

The transport lives in its own top-level package, `cmpnd_ingest`, which this
wheel carries beside `cmpnd`. It imports nothing from `cmpnd` and nothing beyond
the standard library and httpx. `docs/ingest-transport.md` describes it. This
module keeps the name every existing caller imports.

**It aliases rather than re-exports**, and the difference is the point. Two
callers reach past this module's public names into it:
`python-sdk/scripts/capture_review_run.py` replaces ``_encode_json`` to capture
every ingest call, and the SDK's own ``cmpnd.exporter.__getattr__`` forwards
arbitrary attribute reads here. A module that re-bound the public names would
leave both patching a copy — the replacement would land on this module while the
transport kept calling the original, silently. Rebinding ``sys.modules[__name__]``
instead makes the two names one module object, so ``cmpnd.exporter_http is
cmpnd_ingest.exporter_http`` and there is nothing to keep in sync.

The ``TYPE_CHECKING`` branch is for the checker alone, which cannot follow the
rebinding: it states the same identity in the only form a type checker reads.
Names are listed rather than star-imported so that ``X as X`` marks each as a
deliberate re-export.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cmpnd_ingest.exporter_http import BatchExporter as BatchExporter
    from cmpnd_ingest.exporter_http import ExportItem as ExportItem
    from cmpnd_ingest.exporter_http import ExportRetriesExhausted as ExportRetriesExhausted
    from cmpnd_ingest.exporter_http import _encode_json as _encode_json
    from cmpnd_ingest.exporter_http import _is_retryable_export_error as _is_retryable_export_error
    from cmpnd_ingest.exporter_http import _may_resend_a_minting_post as _may_resend_a_minting_post
    from cmpnd_ingest.exporter_http import _send_json as _send_json
    from cmpnd_ingest.exporter_http import logger as logger
else:
    import sys

    from cmpnd_ingest import exporter_http as _impl

    sys.modules[__name__] = _impl
