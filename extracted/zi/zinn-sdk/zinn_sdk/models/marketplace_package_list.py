from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_billing_mode import MarketplaceBillingMode
from ..models.marketplace_package_list_permitted_billing_intervals_item import (
    MarketplacePackageListPermittedBillingIntervalsItem,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_package import MarketplacePackage


T = TypeVar("T", bound="MarketplacePackageList")


@_attrs_define
class MarketplacePackageList:
    """
    Attributes:
        data (list[MarketplacePackage]):
        total (int):
        max_packages (int): This vertical's cap, from a row an operator can change.
        permitted_billing_modes (list[MarketplaceBillingMode] | Unset): What this listing type allows. The form is TOLD
            rather than guessing: a UI that hardcoded both modes would render a control whose every submission is refused.
        permitted_billing_intervals (list[MarketplacePackageListPermittedBillingIntervalsItem] | Unset):
    """

    data: list[MarketplacePackage]
    total: int
    max_packages: int
    permitted_billing_modes: list[MarketplaceBillingMode] | Unset = UNSET
    permitted_billing_intervals: list[MarketplacePackageListPermittedBillingIntervalsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        max_packages = self.max_packages

        permitted_billing_modes: list[str] | Unset = UNSET
        if not isinstance(self.permitted_billing_modes, Unset):
            permitted_billing_modes = []
            for permitted_billing_modes_item_data in self.permitted_billing_modes:
                permitted_billing_modes_item = permitted_billing_modes_item_data.value
                permitted_billing_modes.append(permitted_billing_modes_item)

        permitted_billing_intervals: list[str] | Unset = UNSET
        if not isinstance(self.permitted_billing_intervals, Unset):
            permitted_billing_intervals = []
            for permitted_billing_intervals_item_data in self.permitted_billing_intervals:
                permitted_billing_intervals_item = permitted_billing_intervals_item_data.value
                permitted_billing_intervals.append(permitted_billing_intervals_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "max_packages": max_packages,
            }
        )
        if permitted_billing_modes is not UNSET:
            field_dict["permitted_billing_modes"] = permitted_billing_modes
        if permitted_billing_intervals is not UNSET:
            field_dict["permitted_billing_intervals"] = permitted_billing_intervals

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_package import MarketplacePackage  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = MarketplacePackage.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        max_packages = d.pop("max_packages")

        _permitted_billing_modes = d.pop("permitted_billing_modes", UNSET)
        permitted_billing_modes: list[MarketplaceBillingMode] | Unset = UNSET
        if _permitted_billing_modes is not UNSET:
            permitted_billing_modes = []
            for permitted_billing_modes_item_data in _permitted_billing_modes:
                permitted_billing_modes_item = MarketplaceBillingMode(permitted_billing_modes_item_data)

                permitted_billing_modes.append(permitted_billing_modes_item)

        _permitted_billing_intervals = d.pop("permitted_billing_intervals", UNSET)
        permitted_billing_intervals: list[MarketplacePackageListPermittedBillingIntervalsItem] | Unset = UNSET
        if _permitted_billing_intervals is not UNSET:
            permitted_billing_intervals = []
            for permitted_billing_intervals_item_data in _permitted_billing_intervals:
                permitted_billing_intervals_item = MarketplacePackageListPermittedBillingIntervalsItem(
                    permitted_billing_intervals_item_data
                )

                permitted_billing_intervals.append(permitted_billing_intervals_item)

        marketplace_package_list = cls(
            data=data,
            total=total,
            max_packages=max_packages,
            permitted_billing_modes=permitted_billing_modes,
            permitted_billing_intervals=permitted_billing_intervals,
        )

        marketplace_package_list.additional_properties = d
        return marketplace_package_list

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
