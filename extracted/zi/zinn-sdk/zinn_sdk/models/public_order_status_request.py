from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PublicOrderStatusRequest")


@_attrs_define
class PublicOrderStatusRequest:
    """
    Attributes:
        status_token (str): The `status_token` from `POST /v1/public/checkout`.
    """

    status_token: str

    def to_dict(self) -> dict[str, Any]:
        status_token = self.status_token

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "status_token": status_token,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status_token = d.pop("status_token")

        public_order_status_request = cls(
            status_token=status_token,
        )

        return public_order_status_request
