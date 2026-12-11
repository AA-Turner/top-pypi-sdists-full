from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class SampledError:
    to_xyz_p99: float
    to_xyz_max: float
    from_xyz_p99: float
    from_xyz_max: float

    def __str__(self) -> str: ...

@dataclass(frozen=True)
class ICCWriteResult:
    data: bytes
    method: str
    notes: tuple[str, ...] = ...
    sampled_error: SampledError | None = ...

    @property
    def exact(self) -> bool: ...
    def __bytes__(self) -> bytes: ...
    def __getitem__(self, key: str) -> Any: ...
