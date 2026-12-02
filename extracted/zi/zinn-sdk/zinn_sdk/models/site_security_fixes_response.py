from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_security_fixes_response_data import SiteSecurityFixesResponseData


T = TypeVar("T", bound="SiteSecurityFixesResponse")


@_attrs_define
class SiteSecurityFixesResponse:
    """
    Attributes:
        data (SiteSecurityFixesResponseData):
    """

    data: SiteSecurityFixesResponseData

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
        from ..models.site_security_fixes_response_data import SiteSecurityFixesResponseData  # noqa: PLC0415

        d = dict(src_dict)
        data = SiteSecurityFixesResponseData.from_dict(d.pop("data"))

        site_security_fixes_response = cls(
            data=data,
        )

        return site_security_fixes_response
