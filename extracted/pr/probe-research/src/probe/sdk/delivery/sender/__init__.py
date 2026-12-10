"""sender: send a write now (`Sender`) under one write's failure rules (`SendPolicy`)."""

from .policy import SendPolicy, resolve_policy
from .sender import QueuedWrites, Sender, count_queued_write, is_queue_only, queue_only

__all__ = [
    "QueuedWrites", "SendPolicy", "Sender", "count_queued_write", "is_queue_only", "queue_only", "resolve_policy",
]
