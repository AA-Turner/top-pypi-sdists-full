from collections.abc import Sequence
from .context import Context
from .structure import Chain

def chain_bytes(chain: Chain, ranges: Sequence[list[tuple[float, float]] | None]) -> list: ...

def write_mpet(
    ctx: Context,
    tags: dict,
    notes: list,
) -> bool: ...

def write_calc(
    ctx: Context,
    tags: dict,
    notes: list,
) -> bool: ...
