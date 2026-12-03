from __future__ import annotations
from enum import Enum
from typing import List
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel


class TrialOptionsResponseOptionsItemValuesItem(BaseModel):
    """TrialOptionsResponseOptionsItemValuesItem

    :param value: value
    :type value: str
    :param count: count
    :type count: int
    """

    value: str
    count: int


class TrialOptionsResponseOptionsItemTruncated(Enum):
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
                TrialOptionsResponseOptionsItemTruncated._member_map_.values(),
            )
        )


class TrialOptionsResponseOptionsItem(BaseModel):
    """TrialOptionsResponseOptionsItem

    :param path: path
    :type path: str
    :param values: values
    :type values: List[TrialOptionsResponseOptionsItemValuesItem]
    :param truncated: truncated, defaults to None
    :type truncated: TrialOptionsResponseOptionsItemTruncated, optional
    """

    path: str
    values: List[TrialOptionsResponseOptionsItemValuesItem]
    truncated: Optional[TrialOptionsResponseOptionsItemTruncated] = Field(default=None)


class TrialOptionsResponse(BaseModel):
    """TrialOptionsResponse

    :param options: options
    :type options: List[TrialOptionsResponseOptionsItem]
    """

    options: List[TrialOptionsResponseOptionsItem]
