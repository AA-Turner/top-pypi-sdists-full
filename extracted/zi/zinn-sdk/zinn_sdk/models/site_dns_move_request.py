from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteDnsMoveRequest")


@_attrs_define
class SiteDnsMoveRequest:
    """
    Attributes:
        to_vendor (str): A free provider from `getSiteDnsMove`'s `choices` (`paid` false). Example: desec.
    """

    to_vendor: str

    def to_dict(self) -> dict[str, Any]:
        to_vendor = self.to_vendor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "to_vendor": to_vendor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        to_vendor = d.pop("to_vendor")

        site_dns_move_request = cls(
            to_vendor=to_vendor,
        )

        return site_dns_move_request
