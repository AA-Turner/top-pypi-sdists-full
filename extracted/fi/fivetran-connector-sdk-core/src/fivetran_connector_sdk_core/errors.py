"""What the core raises: for a record or file it cannot handle, and for an error the source reports."""
from typing import Optional


class SdkException(Exception):
    """A record or file the core cannot handle; the message is what the customer reads."""


class ConnectorTask(Exception):
    """The connector reported an error with `op.error`, which ends the sync at once. A connector that catches it and carries
    on does not save the sync: the runner remembers the first error and fails the sync with it."""

    def __init__(self, message: str, trace: Optional[str]):
        super().__init__(f"Connector Sdk Task. Message: {message}" + (f"\n{trace}" if trace else ""))
