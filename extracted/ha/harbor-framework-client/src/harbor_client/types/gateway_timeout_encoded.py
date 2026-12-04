from __future__ import annotations
from enum import Enum
import typing
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_error import BaseError
from .utils.base_model import BaseModel

GatewayTimeoutEncodedTag = typing.Union[typing.Literal["GatewayTimeout"], typing.Any]

GatewayTimeoutEncodedType = typing.Union[typing.Literal["about:blank"], typing.Any]

GatewayTimeoutEncodedTitle = typing.Union[typing.Literal["Gateway Timeout"], typing.Any]


class GatewayTimeoutEncodedStatus(float, Enum):
    """An enumeration representing different categories.

    :cvar _504: 504
    :vartype _504: float
    """

    _504 = 504

    @staticmethod
    def list():
        """Lists all enum values.

        :return: A list of all enum values.
        :rtype: list
        """
        return list(
            map(lambda x: x.value, GatewayTimeoutEncodedStatus._member_map_.values())
        )


# Pydantic validation model for GatewayTimeoutEncoded
class GatewayTimeoutEncodedData(BaseModel):
    """GatewayTimeoutEncoded

    :param tag: tag
    :type tag: GatewayTimeoutEncodedTag
    :param type: type
    :type type: GatewayTimeoutEncodedType
    :param title: title
    :type title: GatewayTimeoutEncodedTitle
    :param status: status
    :type status: GatewayTimeoutEncodedStatus
    :param detail: detail
    :type detail: str
    """

    tag: GatewayTimeoutEncodedTag = Field(
        alias="_tag", serialization_alias="_tag", default="GatewayTimeout"
    )
    type: GatewayTimeoutEncodedType = Field(default="about:blank")
    title: GatewayTimeoutEncodedTitle = Field(default="Gateway Timeout")
    status: GatewayTimeoutEncodedStatus = Field(default=504)
    detail: str


# Error exception class
class GatewayTimeoutEncoded(BaseError):
    """GatewayTimeoutEncoded

    :param tag: tag
    :type tag: GatewayTimeoutEncodedTag
    :param type: type
    :type type: GatewayTimeoutEncodedType
    :param title: title
    :type title: GatewayTimeoutEncodedTitle
    :param status: status
    :type status: GatewayTimeoutEncodedStatus
    :param detail: detail
    :type detail: str
    """

    _model_class = GatewayTimeoutEncodedData
