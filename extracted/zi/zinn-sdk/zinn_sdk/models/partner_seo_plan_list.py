from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_seo_plan_list_brand_status import PartnerSeoPlanListBrandStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_seo_plan import PartnerSeoPlan


T = TypeVar("T", bound="PartnerSeoPlanList")


@_attrs_define
class PartnerSeoPlanList:
    """
    Attributes:
        results (list[PartnerSeoPlan]):
        brand_status (PartnerSeoPlanListBrandStatus | Unset): Only with ?brand=. One SEO Autopilot-family plan per brand
            host, GLOBALLY (every partner customer and every direct buyer). yours = this customer holds a live plan; blocked
            = someone else does (who is never shown); free = a create may go ahead.
    """

    results: list[PartnerSeoPlan]
    brand_status: PartnerSeoPlanListBrandStatus | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        brand_status: str | Unset = UNSET
        if not isinstance(self.brand_status, Unset):
            brand_status = self.brand_status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "results": results,
            }
        )
        if brand_status is not UNSET:
            field_dict["brand_status"] = brand_status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_seo_plan import PartnerSeoPlan  # noqa: PLC0415

        d = dict(src_dict)
        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = PartnerSeoPlan.from_dict(results_item_data)

            results.append(results_item)

        _brand_status = d.pop("brand_status", UNSET)
        brand_status: PartnerSeoPlanListBrandStatus | Unset
        if isinstance(_brand_status, Unset):
            brand_status = UNSET
        else:
            brand_status = PartnerSeoPlanListBrandStatus(_brand_status)

        partner_seo_plan_list = cls(
            results=results,
            brand_status=brand_status,
        )

        partner_seo_plan_list.additional_properties = d
        return partner_seo_plan_list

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
