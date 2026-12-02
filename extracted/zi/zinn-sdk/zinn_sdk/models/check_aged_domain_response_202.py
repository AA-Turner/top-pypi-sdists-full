from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.aged_domain_live_check import AgedDomainLiveCheck


T = TypeVar("T", bound="CheckAgedDomainResponse202")


@_attrs_define
class CheckAgedDomainResponse202:
    """
    Attributes:
        live (AgedDomainLiveCheck):
        available (bool):
    """

    live: AgedDomainLiveCheck
    available: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        live = self.live.to_dict()

        available = self.available

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "live": live,
                "available": available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.aged_domain_live_check import AgedDomainLiveCheck  # noqa: PLC0415

        d = dict(src_dict)
        live = AgedDomainLiveCheck.from_dict(d.pop("live"))

        available = d.pop("available")

        check_aged_domain_response_202 = cls(
            live=live,
            available=available,
        )

        check_aged_domain_response_202.additional_properties = d
        return check_aged_domain_response_202

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
