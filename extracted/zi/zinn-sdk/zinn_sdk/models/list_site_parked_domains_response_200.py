from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_parked_domain import SiteParkedDomain


T = TypeVar("T", bound="ListSiteParkedDomainsResponse200")


@_attrs_define
class ListSiteParkedDomainsResponse200:
    """
    Attributes:
        available (bool):
        reason (str): `not_fleet` (not on our servers) or `server_removed` (its cloud server was destroyed) when
            unavailable.
        limit (int): Parked domains one site may carry.
        data (list[SiteParkedDomain]):
    """

    available: bool
    reason: str
    limit: int
    data: list[SiteParkedDomain]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason

        limit = self.limit

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "limit": limit,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_parked_domain import SiteParkedDomain  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        reason = d.pop("reason")

        limit = d.pop("limit")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteParkedDomain.from_dict(data_item_data)

            data.append(data_item)

        list_site_parked_domains_response_200 = cls(
            available=available,
            reason=reason,
            limit=limit,
            data=data,
        )

        list_site_parked_domains_response_200.additional_properties = d
        return list_site_parked_domains_response_200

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
