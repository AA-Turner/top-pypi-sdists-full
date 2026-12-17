"""outbox_root: where the outbox lives (its root, picked from where its service is, and the private $TMPDIR fallback),
and the roots jobs here left beside it (`job_roots`)."""

from probe.foundation.outbox_root.outbox_root import (
    JOB_OUTBOX_NAME,
    OutboxPlace,
    Placement,
    ensure_private_fallback_root,
    fix_outbox_root,
    get_fallback_bases,
    get_fallback_root,
    get_home_outbox_root,
    get_local_state_dir,
    get_outbox_place,
    get_outbox_root,
    get_shared_outbox_root,
    is_trusted_dir,
    set_job_outbox_root,
)
from probe.foundation.outbox_root.job_roots import (
    OWN_FALLBACK_ROOT_NAME,
    OWN_ROOT_NAME,
    RECORDED_ROOTS_DIRNAME,
    get_job_outbox_roots,
    get_recorded_outbox_roots,
    record_outbox_root,
)

__all__ = [
    "JOB_OUTBOX_NAME", "OWN_FALLBACK_ROOT_NAME", "OWN_ROOT_NAME", "RECORDED_ROOTS_DIRNAME", "OutboxPlace", "Placement",
    "ensure_private_fallback_root", "fix_outbox_root", "get_fallback_bases", "get_fallback_root", "get_home_outbox_root",
    "get_job_outbox_roots", "get_local_state_dir", "get_outbox_place", "get_outbox_root", "get_recorded_outbox_roots",
    "get_shared_outbox_root", "is_trusted_dir", "record_outbox_root", "set_job_outbox_root",
]
