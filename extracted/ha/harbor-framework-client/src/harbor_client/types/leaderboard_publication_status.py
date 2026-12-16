from __future__ import annotations
import typing
from typing import Any

LeaderboardPublicationStatus = typing.Union[
    typing.Literal[
        "pending",
        "publishing",
        "published",
        "partially_published",
        "retry",
        "needs_attention",
        "canceled",
    ],
    typing.Any,
]
