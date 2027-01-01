"""What a destination reports after sending its rows to a connection."""

from dataclasses import dataclass

DELIVERY_METADATA_KEY = "segmentstream/delivery"
# The rejected count as its own integer entry, which run observations carry like a row count.
REJECTED_METADATA_KEY = "segmentstream/rejected"


@dataclass(frozen=True)
class Delivery:
    """Rows a destination sent, and rows the receiving system refused."""

    sent: int
    rejected: int = 0

    def __post_init__(self) -> None:
        for name in ("sent", "rejected"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"Delivery {name} must be a non-negative integer.")
