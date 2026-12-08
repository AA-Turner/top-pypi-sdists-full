from typing import TYPE_CHECKING, TypeVar

import msgspec

ClassT = TypeVar("ClassT")

MissingSentryType = msgspec.UnsetType
MISSING_SENTRY = msgspec.UNSET

# The MissingSentryType is expected to come first for serialization parsing
if TYPE_CHECKING:
    type MissingType[ClassT] = MissingSentryType | ClassT
else:
    MissingType = MissingSentryType | ClassT


def coalesce_missing_sentry[ClassT](value: MissingType[ClassT]) -> ClassT | None:
    return None if isinstance(value, MissingSentryType) else value
