from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.paid_resource import PaidResource
    from ..models.paid_resource_list_accounts_item import PaidResourceListAccountsItem
    from ..models.paid_resource_list_totals_item import PaidResourceListTotalsItem


T = TypeVar("T", bound="PaidResourceList")


@_attrs_define
class PaidResourceList:
    """
    Attributes:
        data (list[PaidResource]):
        totals (list[PaidResourceListTotalsItem]):
        unpriced (int): Resources whose supplier states no price.
        accounts (list[PaidResourceListAccountsItem]):
    """

    data: list[PaidResource]
    totals: list[PaidResourceListTotalsItem]
    unpriced: int
    accounts: list[PaidResourceListAccountsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        totals = []
        for totals_item_data in self.totals:
            totals_item = totals_item_data.to_dict()
            totals.append(totals_item)

        unpriced = self.unpriced

        accounts = []
        for accounts_item_data in self.accounts:
            accounts_item = accounts_item_data.to_dict()
            accounts.append(accounts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "totals": totals,
                "unpriced": unpriced,
                "accounts": accounts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.paid_resource import PaidResource  # noqa: PLC0415
        from ..models.paid_resource_list_accounts_item import PaidResourceListAccountsItem  # noqa: PLC0415
        from ..models.paid_resource_list_totals_item import PaidResourceListTotalsItem  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = PaidResource.from_dict(data_item_data)

            data.append(data_item)

        totals = []
        _totals = d.pop("totals")
        for totals_item_data in _totals:
            totals_item = PaidResourceListTotalsItem.from_dict(totals_item_data)

            totals.append(totals_item)

        unpriced = d.pop("unpriced")

        accounts = []
        _accounts = d.pop("accounts")
        for accounts_item_data in _accounts:
            accounts_item = PaidResourceListAccountsItem.from_dict(accounts_item_data)

            accounts.append(accounts_item)

        paid_resource_list = cls(
            data=data,
            totals=totals,
            unpriced=unpriced,
            accounts=accounts,
        )

        paid_resource_list.additional_properties = d
        return paid_resource_list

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
