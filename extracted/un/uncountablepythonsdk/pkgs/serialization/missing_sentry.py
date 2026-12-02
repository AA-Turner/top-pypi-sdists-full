from typing import TypeAlias, TypeVar

import msgspec

ClassT = TypeVar("ClassT")

MissingSentryType: TypeAlias = msgspec.UnsetType
MISSING_SENTRY = msgspec.UNSET

# The MissingSentryType is expected to come first for serialization parsing
MissingType: TypeAlias = MissingSentryType | ClassT


def coalesce_missing_sentry(value: MissingType[ClassT]) -> ClassT | None:
    return None if isinstance(value, MissingSentryType) else value
