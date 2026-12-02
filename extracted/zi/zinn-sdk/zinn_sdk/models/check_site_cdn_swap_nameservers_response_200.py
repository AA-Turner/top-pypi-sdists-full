from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.cdn_swap_check import CdnSwapCheck


T = TypeVar("T", bound="CheckSiteCdnSwapNameserversResponse200")


@_attrs_define
class CheckSiteCdnSwapNameserversResponse200:
    """
    Attributes:
        data (CdnSwapCheck): "Check now" for a CDN move waiting on the domain's nameservers (CDNMOVE): what the domain
            uses right now against what the move needs.
    """

    data: CdnSwapCheck

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_swap_check import CdnSwapCheck  # noqa: PLC0415

        d = dict(src_dict)
        data = CdnSwapCheck.from_dict(d.pop("data"))

        check_site_cdn_swap_nameservers_response_200 = cls(
            data=data,
        )

        return check_site_cdn_swap_nameservers_response_200
