"""outbox_root: where the outbox lives (its root, picked from where its service is, and the private $TMPDIR fallback)."""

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

__all__ = [
    "JOB_OUTBOX_NAME", "OutboxPlace", "Placement", "ensure_private_fallback_root", "fix_outbox_root",
    "get_fallback_bases", "get_fallback_root", "get_home_outbox_root", "get_local_state_dir", "get_outbox_place", "get_outbox_root",
    "get_shared_outbox_root", "is_trusted_dir", "set_job_outbox_root",
]
