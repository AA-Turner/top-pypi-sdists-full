from collections.abc import Iterable
from typing import Any

def resolve_channels_and_domain(
    n_channels: int | None,
    domain: Any,
) -> tuple[int, list[tuple[float, float]]]: ...
def check_circular_channels(channels: Iterable[int], n_channels: int) -> frozenset: ...
