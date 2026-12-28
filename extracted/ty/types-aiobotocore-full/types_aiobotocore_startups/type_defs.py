"""
Type annotations for startups service type definitions.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_startups/type_defs/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from types_aiobotocore_startups.type_defs import ResponseMetadataTypeDef

    data: ResponseMetadataTypeDef = ...
    ```
"""

from __future__ import annotations

import sys

from .literals import SpendSummaryErrorCodeType

if sys.version_info >= (3, 12):
    from typing import Literal, NotRequired, TypedDict
else:
    from typing_extensions import Literal, NotRequired, TypedDict


__all__ = (
    "GetSpendSummaryOutputTypeDef",
    "ResponseMetadataTypeDef",
    "SpendSummaryCostBreakdownEntryTypeDef",
    "SpendSummaryCostResultTypeDef",
    "SpendSummaryCostTypeDef",
    "SpendSummaryCreditsResultTypeDef",
    "SpendSummaryCreditsTypeDef",
    "SpendSummaryErrorTypeDef",
    "SpendSummaryForecastResultTypeDef",
    "SpendSummaryForecastTypeDef",
)


class ResponseMetadataTypeDef(TypedDict):
    RequestId: str
    HTTPStatusCode: int
    HTTPHeaders: dict[str, str]
    RetryAttempts: int
    HostId: NotRequired[str]


class SpendSummaryCostBreakdownEntryTypeDef(TypedDict):
    start: str
    end: str
    services: dict[str, str]


class SpendSummaryErrorTypeDef(TypedDict):
    code: SpendSummaryErrorCodeType
    message: str


class SpendSummaryCreditsResultTypeDef(TypedDict):
    balance: str
    estimatedExhaustionDate: NotRequired[str]


class SpendSummaryForecastResultTypeDef(TypedDict):
    currentMonth: str
    nextMonth: str


class SpendSummaryCostResultTypeDef(TypedDict):
    lastMonth: str
    lastThirtyDayAverage: str
    lastThirtyDayServiceBreakdown: dict[str, str]
    monthToDate: str
    weeklyBreakdown: list[SpendSummaryCostBreakdownEntryTypeDef]


class SpendSummaryCreditsTypeDef(TypedDict):
    result: NotRequired[SpendSummaryCreditsResultTypeDef]
    error: NotRequired[SpendSummaryErrorTypeDef]


class SpendSummaryForecastTypeDef(TypedDict):
    result: NotRequired[SpendSummaryForecastResultTypeDef]
    error: NotRequired[SpendSummaryErrorTypeDef]


class SpendSummaryCostTypeDef(TypedDict):
    result: NotRequired[SpendSummaryCostResultTypeDef]
    error: NotRequired[SpendSummaryErrorTypeDef]


GetSpendSummaryOutputTypeDef = TypedDict(
    "GetSpendSummaryOutputTypeDef",
    {
        "currencyUnit": Literal["USD"],
        "asOfDate": str,
        "credits": SpendSummaryCreditsTypeDef,
        "cost": SpendSummaryCostTypeDef,
        "forecast": SpendSummaryForecastTypeDef,
        "ResponseMetadata": ResponseMetadataTypeDef,
    },
)
