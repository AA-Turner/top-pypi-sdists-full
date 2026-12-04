from __future__ import annotations
from enum import Enum
import typing
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_error import BaseError
from .utils.base_model import BaseModel

GoneEncodedTag = typing.Union[typing.Literal["Gone"], typing.Any]

GoneEncodedType = typing.Union[typing.Literal["about:blank"], typing.Any]

GoneEncodedTitle = typing.Union[typing.Literal["Gone"], typing.Any]


class GoneEncodedStatus(float, Enum):
    """An enumeration representing different categories.

    :cvar _410: 410
    :vartype _410: float
    """

    _410 = 410

    @staticmethod
    def list():
        """Lists all enum values.

        :return: A list of all enum values.
        :rtype: list
        """
        return list(map(lambda x: x.value, GoneEncodedStatus._member_map_.values()))


# Pydantic validation model for GoneEncoded
class GoneEncodedData(BaseModel):
    """GoneEncoded

    :param tag: tag
    :type tag: GoneEncodedTag
    :param type: type
    :type type: GoneEncodedType
    :param title: title
    :type title: GoneEncodedTitle
    :param status: status
    :type status: GoneEncodedStatus
    :param detail: detail
    :type detail: str
    """

    tag: GoneEncodedTag = Field(
        alias="_tag", serialization_alias="_tag", default="Gone"
    )
    type: GoneEncodedType = Field(default="about:blank")
    title: GoneEncodedTitle = Field(default="Gone")
    status: GoneEncodedStatus = Field(default=410)
    detail: str


# Error exception class
class GoneEncoded(BaseError):
    """GoneEncoded

    :param tag: tag
    :type tag: GoneEncodedTag
    :param type: type
    :type type: GoneEncodedType
    :param title: title
    :type title: GoneEncodedTitle
    :param status: status
    :type status: GoneEncodedStatus
    :param detail: detail
    :type detail: str
    """

    _model_class = GoneEncodedData
