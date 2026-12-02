from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_imported_account_campaigns_item import AdsImportedAccountCampaignsItem
    from ..models.ads_imported_account_conversion_actions_item import AdsImportedAccountConversionActionsItem
    from ..models.ads_imported_account_totals import AdsImportedAccountTotals


T = TypeVar("T", bound="AdsImportedAccount")


@_attrs_define
class AdsImportedAccount:
    """za-262: a connected Google Ads account's structure as read (read only). Money is integer micros of `currency`, never
    a float; a shared budget is counted once in `enabled_daily_budget_micros`.

        Attributes:
            account_name (str):
            currency (str):
            optimization_score_pct (int | None):
            read_at (datetime.datetime):
            totals (AdsImportedAccountTotals):
            campaigns (list[AdsImportedAccountCampaignsItem]):
            conversion_actions (list[AdsImportedAccountConversionActionsItem]):
    """

    account_name: str
    currency: str
    optimization_score_pct: int | None
    read_at: datetime.datetime
    totals: AdsImportedAccountTotals
    campaigns: list[AdsImportedAccountCampaignsItem]
    conversion_actions: list[AdsImportedAccountConversionActionsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        account_name = self.account_name

        currency = self.currency

        optimization_score_pct: int | None
        optimization_score_pct = self.optimization_score_pct

        read_at = self.read_at.isoformat()

        totals = self.totals.to_dict()

        campaigns = []
        for campaigns_item_data in self.campaigns:
            campaigns_item = campaigns_item_data.to_dict()
            campaigns.append(campaigns_item)

        conversion_actions = []
        for conversion_actions_item_data in self.conversion_actions:
            conversion_actions_item = conversion_actions_item_data.to_dict()
            conversion_actions.append(conversion_actions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "account_name": account_name,
                "currency": currency,
                "optimization_score_pct": optimization_score_pct,
                "read_at": read_at,
                "totals": totals,
                "campaigns": campaigns,
                "conversion_actions": conversion_actions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_imported_account_campaigns_item import AdsImportedAccountCampaignsItem  # noqa: PLC0415
        from ..models.ads_imported_account_conversion_actions_item import AdsImportedAccountConversionActionsItem  # noqa: PLC0415
        from ..models.ads_imported_account_totals import AdsImportedAccountTotals  # noqa: PLC0415

        d = dict(src_dict)
        account_name = d.pop("account_name")

        currency = d.pop("currency")

        def _parse_optimization_score_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        optimization_score_pct = _parse_optimization_score_pct(d.pop("optimization_score_pct"))

        read_at = datetime.datetime.fromisoformat(d.pop("read_at"))

        totals = AdsImportedAccountTotals.from_dict(d.pop("totals"))

        campaigns = []
        _campaigns = d.pop("campaigns")
        for campaigns_item_data in _campaigns:
            campaigns_item = AdsImportedAccountCampaignsItem.from_dict(campaigns_item_data)

            campaigns.append(campaigns_item)

        conversion_actions = []
        _conversion_actions = d.pop("conversion_actions")
        for conversion_actions_item_data in _conversion_actions:
            conversion_actions_item = AdsImportedAccountConversionActionsItem.from_dict(conversion_actions_item_data)

            conversion_actions.append(conversion_actions_item)

        ads_imported_account = cls(
            account_name=account_name,
            currency=currency,
            optimization_score_pct=optimization_score_pct,
            read_at=read_at,
            totals=totals,
            campaigns=campaigns,
            conversion_actions=conversion_actions,
        )

        ads_imported_account.additional_properties = d
        return ads_imported_account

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
