from collections.abc import Iterable
from ._errors import UnknownNameError

__all__ = ["normalize_name", "unknown_name"]

def normalize_name(name: object) -> str: ...
def unknown_name(
    kind: str,
    name: object,
    names: Iterable[str],
    listing: str | None = None,
    error: type[UnknownNameError] = UnknownNameError,
) -> UnknownNameError: ...
