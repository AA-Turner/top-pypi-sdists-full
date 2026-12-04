from __future__ import annotations
from enum import Enum
import typing
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_error import BaseError
from .utils.base_model import BaseModel

BadGatewayEncodedTag = typing.Union[typing.Literal["BadGateway"], typing.Any]

BadGatewayEncodedType = typing.Union[typing.Literal["about:blank"], typing.Any]

BadGatewayEncodedTitle = typing.Union[typing.Literal["Bad Gateway"], typing.Any]


class BadGatewayEncodedStatus(float, Enum):
    """An enumeration representing different categories.

    :cvar _502: 502
    :vartype _502: float
    """

    _502 = 502

    @staticmethod
    def list():
        """Lists all enum values.

        :return: A list of all enum values.
        :rtype: list
        """
        return list(
            map(lambda x: x.value, BadGatewayEncodedStatus._member_map_.values())
        )


# Pydantic validation model for BadGatewayEncoded
class BadGatewayEncodedData(BaseModel):
    """BadGatewayEncoded

    :param tag: tag
    :type tag: BadGatewayEncodedTag
    :param type: type
    :type type: BadGatewayEncodedType
    :param title: title
    :type title: BadGatewayEncodedTitle
    :param status: status
    :type status: BadGatewayEncodedStatus
    :param detail: detail
    :type detail: str
    """

    tag: BadGatewayEncodedTag = Field(
        alias="_tag", serialization_alias="_tag", default="BadGateway"
    )
    type: BadGatewayEncodedType = Field(default="about:blank")
    title: BadGatewayEncodedTitle = Field(default="Bad Gateway")
    status: BadGatewayEncodedStatus = Field(default=502)
    detail: str


# Error exception class
class BadGatewayEncoded(BaseError):
    """BadGatewayEncoded

    :param tag: tag
    :type tag: BadGatewayEncodedTag
    :param type: type
    :type type: BadGatewayEncodedType
    :param title: title
    :type title: BadGatewayEncodedTitle
    :param status: status
    :type status: BadGatewayEncodedStatus
    :param detail: detail
    :type detail: str
    """

    _model_class = BadGatewayEncodedData
