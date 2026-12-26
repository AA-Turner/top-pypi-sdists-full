"""left_records/: the capture windows an ended close left to the outbox, until what they queued is sent."""

from probe.sdk.delivery.outbox.left_records.left_records import LEFT_DIR, LeftRecords

__all__ = ["LEFT_DIR", "LeftRecords"]
