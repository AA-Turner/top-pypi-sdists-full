from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.lead_find_keys_status_vendors_item import LeadFindKeysStatusVendorsItem


T = TypeVar("T", bound="LeadFindKeysStatus")


@_attrs_define
class LeadFindKeysStatus:
    """
    Attributes:
        vendors (list[LeadFindKeysStatusVendorsItem]):
        credits_ (float | None | Unset): Credits left on the customer's own key (on connect only).
    """

    vendors: list[LeadFindKeysStatusVendorsItem]
    credits_: float | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendors = []
        for vendors_item_data in self.vendors:
            vendors_item = vendors_item_data.to_dict()
            vendors.append(vendors_item)

        credits_: float | None | Unset
        if isinstance(self.credits_, Unset):
            credits_ = UNSET
        else:
            credits_ = self.credits_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendors": vendors,
            }
        )
        if credits_ is not UNSET:
            field_dict["credits"] = credits_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.lead_find_keys_status_vendors_item import LeadFindKeysStatusVendorsItem  # noqa: PLC0415

        d = dict(src_dict)
        vendors = []
        _vendors = d.pop("vendors")
        for vendors_item_data in _vendors:
            vendors_item = LeadFindKeysStatusVendorsItem.from_dict(vendors_item_data)

            vendors.append(vendors_item)

        def _parse_credits_(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        credits_ = _parse_credits_(d.pop("credits", UNSET))

        lead_find_keys_status = cls(
            vendors=vendors,
            credits_=credits_,
        )

        lead_find_keys_status.additional_properties = d
        return lead_find_keys_status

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
