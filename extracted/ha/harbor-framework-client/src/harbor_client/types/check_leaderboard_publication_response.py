from __future__ import annotations
from enum import Enum
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel


class CheckLeaderboardPublicationResponseOk(Enum):
    """An enumeration representing different categories.

    :cvar TRUE: True
    :vartype TRUE: str
    """

    TRUE = True

    @staticmethod
    def list():
        """Lists all enum values.

        :return: A list of all enum values.
        :rtype: list
        """
        return list(
            map(
                lambda x: x.value,
                CheckLeaderboardPublicationResponseOk._member_map_.values(),
            )
        )


class CheckLeaderboardPublicationResponse(BaseModel):
    """CheckLeaderboardPublicationResponse

    :param ok: ok
    :type ok: CheckLeaderboardPublicationResponseOk
    """

    ok: CheckLeaderboardPublicationResponseOk = Field(default=True)
