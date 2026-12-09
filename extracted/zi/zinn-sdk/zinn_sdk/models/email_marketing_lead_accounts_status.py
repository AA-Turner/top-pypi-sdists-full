from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_lead_accounts_status_vendors_item import EmailMarketingLeadAccountsStatusVendorsItem


T = TypeVar("T", bound="EmailMarketingLeadAccountsStatus")


@_attrs_define
class EmailMarketingLeadAccountsStatus:
    """
    Attributes:
        vendors (list[EmailMarketingLeadAccountsStatusVendorsItem]):
        account (None | str | Unset):
        plan (None | str | Unset):
    """

    vendors: list[EmailMarketingLeadAccountsStatusVendorsItem]
    account: None | str | Unset = UNSET
    plan: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendors = []
        for vendors_item_data in self.vendors:
            vendors_item = vendors_item_data.to_dict()
            vendors.append(vendors_item)

        account: None | str | Unset
        if isinstance(self.account, Unset):
            account = UNSET
        else:
            account = self.account

        plan: None | str | Unset
        if isinstance(self.plan, Unset):
            plan = UNSET
        else:
            plan = self.plan

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendors": vendors,
            }
        )
        if account is not UNSET:
            field_dict["account"] = account
        if plan is not UNSET:
            field_dict["plan"] = plan

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_lead_accounts_status_vendors_item import (
            EmailMarketingLeadAccountsStatusVendorsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        vendors = []
        _vendors = d.pop("vendors")
        for vendors_item_data in _vendors:
            vendors_item = EmailMarketingLeadAccountsStatusVendorsItem.from_dict(vendors_item_data)

            vendors.append(vendors_item)

        def _parse_account(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        account = _parse_account(d.pop("account", UNSET))

        def _parse_plan(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        plan = _parse_plan(d.pop("plan", UNSET))

        email_marketing_lead_accounts_status = cls(
            vendors=vendors,
            account=account,
            plan=plan,
        )

        email_marketing_lead_accounts_status.additional_properties = d
        return email_marketing_lead_accounts_status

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
