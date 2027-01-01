from datetime import UTC, datetime
from enum import Enum
from typing import Annotated

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    PlainSerializer,
)
from pydantic.types import StringConstraints

from elementary_runtime.protocol.limits import (
    MAX_DISPLAY_NAME_LENGTH,
    MAX_ERROR_MESSAGE_LENGTH,
    MAX_ID_LENGTH,
    MAX_INSTANCE_ID_LENGTH,
    MAX_INSTANCE_ID_PREFIX_LENGTH,
    MAX_NON_EMPTY_STR_LENGTH,
    MAX_QUERY_TAG_LENGTH,
)

INSTANCE_ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$"
QUERY_TAG_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$"


class ProtocolModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class ProtocolEnum(str, Enum):
    def __str__(self) -> str:
        return str(self.value)


def to_utc(value: datetime) -> datetime:
    return value.astimezone(UTC)


def utc_isoformat(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


UtcDatetime = Annotated[
    AwareDatetime,
    AfterValidator(to_utc),
    PlainSerializer(utc_isoformat, when_used="json"),
]

InstanceId = Annotated[
    str,
    StringConstraints(
        min_length=1,
        max_length=MAX_INSTANCE_ID_LENGTH,
        pattern=INSTANCE_ID_PATTERN,
    ),
]

InstanceIdPrefix = Annotated[
    str,
    StringConstraints(
        min_length=1,
        max_length=MAX_INSTANCE_ID_PREFIX_LENGTH,
        pattern=INSTANCE_ID_PATTERN,
    ),
]

IdStr = Annotated[str, StringConstraints(min_length=1, max_length=MAX_ID_LENGTH)]

QueryTag = Annotated[
    str,
    StringConstraints(
        min_length=1,
        max_length=MAX_QUERY_TAG_LENGTH,
        pattern=QUERY_TAG_PATTERN,
    ),
]

NonEmptyStr = Annotated[
    str,
    StringConstraints(min_length=1, max_length=MAX_NON_EMPTY_STR_LENGTH),
]

DisplayName = Annotated[
    str,
    StringConstraints(min_length=1, max_length=MAX_DISPLAY_NAME_LENGTH),
]

ErrorMessage = Annotated[
    str,
    StringConstraints(min_length=1, max_length=MAX_ERROR_MESSAGE_LENGTH),
]
