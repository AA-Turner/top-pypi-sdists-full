from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_business_live_summary_window_days import AdminBusinessLiveSummaryWindowDays

if TYPE_CHECKING:
    from ..models.admin_business_live_money import AdminBusinessLiveMoney
    from ..models.admin_business_live_summary_counts import AdminBusinessLiveSummaryCounts
    from ..models.admin_business_live_summary_hosting_funnels import AdminBusinessLiveSummaryHostingFunnels
    from ..models.admin_business_live_summary_plugin_funnels_item import AdminBusinessLiveSummaryPluginFunnelsItem


T = TypeVar("T", bound="AdminBusinessLiveSummary")


@_attrs_define
class AdminBusinessLiveSummary:
    """
    Attributes:
        window_days (AdminBusinessLiveSummaryWindowDays):
        since (datetime.datetime):
        until (datetime.datetime):
        counts (AdminBusinessLiveSummaryCounts): Per feed kind.
        money_in (list[AdminBusinessLiveMoney]):
        money_out (list[AdminBusinessLiveMoney]):
        hosting_funnels (AdminBusinessLiveSummaryHostingFunnels):
        plugin_funnels (list[AdminBusinessLiveSummaryPluginFunnelsItem]):
    """

    window_days: AdminBusinessLiveSummaryWindowDays
    since: datetime.datetime
    until: datetime.datetime
    counts: AdminBusinessLiveSummaryCounts
    money_in: list[AdminBusinessLiveMoney]
    money_out: list[AdminBusinessLiveMoney]
    hosting_funnels: AdminBusinessLiveSummaryHostingFunnels
    plugin_funnels: list[AdminBusinessLiveSummaryPluginFunnelsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        window_days = self.window_days.value

        since = self.since.isoformat()

        until = self.until.isoformat()

        counts = self.counts.to_dict()

        money_in = []
        for money_in_item_data in self.money_in:
            money_in_item = money_in_item_data.to_dict()
            money_in.append(money_in_item)

        money_out = []
        for money_out_item_data in self.money_out:
            money_out_item = money_out_item_data.to_dict()
            money_out.append(money_out_item)

        hosting_funnels = self.hosting_funnels.to_dict()

        plugin_funnels = []
        for plugin_funnels_item_data in self.plugin_funnels:
            plugin_funnels_item = plugin_funnels_item_data.to_dict()
            plugin_funnels.append(plugin_funnels_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "window_days": window_days,
                "since": since,
                "until": until,
                "counts": counts,
                "money_in": money_in,
                "money_out": money_out,
                "hosting_funnels": hosting_funnels,
                "plugin_funnels": plugin_funnels,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_business_live_money import AdminBusinessLiveMoney  # noqa: PLC0415
        from ..models.admin_business_live_summary_counts import AdminBusinessLiveSummaryCounts  # noqa: PLC0415
        from ..models.admin_business_live_summary_hosting_funnels import AdminBusinessLiveSummaryHostingFunnels  # noqa: PLC0415
        from ..models.admin_business_live_summary_plugin_funnels_item import AdminBusinessLiveSummaryPluginFunnelsItem  # noqa: PLC0415

        d = dict(src_dict)
        window_days = AdminBusinessLiveSummaryWindowDays(d.pop("window_days"))

        since = datetime.datetime.fromisoformat(d.pop("since"))

        until = datetime.datetime.fromisoformat(d.pop("until"))

        counts = AdminBusinessLiveSummaryCounts.from_dict(d.pop("counts"))

        money_in = []
        _money_in = d.pop("money_in")
        for money_in_item_data in _money_in:
            money_in_item = AdminBusinessLiveMoney.from_dict(money_in_item_data)

            money_in.append(money_in_item)

        money_out = []
        _money_out = d.pop("money_out")
        for money_out_item_data in _money_out:
            money_out_item = AdminBusinessLiveMoney.from_dict(money_out_item_data)

            money_out.append(money_out_item)

        hosting_funnels = AdminBusinessLiveSummaryHostingFunnels.from_dict(d.pop("hosting_funnels"))

        plugin_funnels = []
        _plugin_funnels = d.pop("plugin_funnels")
        for plugin_funnels_item_data in _plugin_funnels:
            plugin_funnels_item = AdminBusinessLiveSummaryPluginFunnelsItem.from_dict(plugin_funnels_item_data)

            plugin_funnels.append(plugin_funnels_item)

        admin_business_live_summary = cls(
            window_days=window_days,
            since=since,
            until=until,
            counts=counts,
            money_in=money_in,
            money_out=money_out,
            hosting_funnels=hosting_funnels,
            plugin_funnels=plugin_funnels,
        )

        admin_business_live_summary.additional_properties = d
        return admin_business_live_summary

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
