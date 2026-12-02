from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminBusinessLiveSummaryPluginFunnelsItem")


@_attrs_define
class AdminBusinessLiveSummaryPluginFunnelsItem:
    """
    Attributes:
        product (str):
        name (str):
        wporg_downloads_last_day (int | None):
        wporg_active_installs (int | None):
        download_clicks (int):
        installs (int):
        checkout_clicks (int):
        trials (int):
        paid (int):
        renewals (int):
        cancellations (int):
    """

    product: str
    name: str
    wporg_downloads_last_day: int | None
    wporg_active_installs: int | None
    download_clicks: int
    installs: int
    checkout_clicks: int
    trials: int
    paid: int
    renewals: int
    cancellations: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product = self.product

        name = self.name

        wporg_downloads_last_day: int | None
        wporg_downloads_last_day = self.wporg_downloads_last_day

        wporg_active_installs: int | None
        wporg_active_installs = self.wporg_active_installs

        download_clicks = self.download_clicks

        installs = self.installs

        checkout_clicks = self.checkout_clicks

        trials = self.trials

        paid = self.paid

        renewals = self.renewals

        cancellations = self.cancellations

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product": product,
                "name": name,
                "wporg_downloads_last_day": wporg_downloads_last_day,
                "wporg_active_installs": wporg_active_installs,
                "download_clicks": download_clicks,
                "installs": installs,
                "checkout_clicks": checkout_clicks,
                "trials": trials,
                "paid": paid,
                "renewals": renewals,
                "cancellations": cancellations,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product = d.pop("product")

        name = d.pop("name")

        def _parse_wporg_downloads_last_day(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        wporg_downloads_last_day = _parse_wporg_downloads_last_day(d.pop("wporg_downloads_last_day"))

        def _parse_wporg_active_installs(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        wporg_active_installs = _parse_wporg_active_installs(d.pop("wporg_active_installs"))

        download_clicks = d.pop("download_clicks")

        installs = d.pop("installs")

        checkout_clicks = d.pop("checkout_clicks")

        trials = d.pop("trials")

        paid = d.pop("paid")

        renewals = d.pop("renewals")

        cancellations = d.pop("cancellations")

        admin_business_live_summary_plugin_funnels_item = cls(
            product=product,
            name=name,
            wporg_downloads_last_day=wporg_downloads_last_day,
            wporg_active_installs=wporg_active_installs,
            download_clicks=download_clicks,
            installs=installs,
            checkout_clicks=checkout_clicks,
            trials=trials,
            paid=paid,
            renewals=renewals,
            cancellations=cancellations,
        )

        admin_business_live_summary_plugin_funnels_item.additional_properties = d
        return admin_business_live_summary_plugin_funnels_item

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
