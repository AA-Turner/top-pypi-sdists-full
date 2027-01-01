"""Public session identities for callers without an upstream allocator."""

from datetime import datetime, timezone
import re
import secrets


def new_session_id(label: str) -> str:
    """Combine a bounded label, UTC seconds and 50 random bits."""
    label = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")[:16].rstrip("-") or "agent"
    suffix = "".join(secrets.choice("0123456789abcdefghjkmnpqrstvwxyz") for _ in range(10))
    return f"{label}-{datetime.now(timezone.utc):%y%m%d-%H%M%Sz}-{suffix}"
