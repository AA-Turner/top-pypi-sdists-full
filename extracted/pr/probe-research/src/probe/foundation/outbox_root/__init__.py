"""outbox_root: where the outbox lives (its root and the private $TMPDIR fallback)."""

from probe.foundation.outbox_root.outbox_root import (
    ensure_private_fallback_root,
    get_fallback_bases,
    get_fallback_root,
    get_outbox_root,
    is_trusted_dir,
)

__all__ = ["ensure_private_fallback_root", "get_fallback_bases", "get_fallback_root", "get_outbox_root", "is_trusted_dir"]
