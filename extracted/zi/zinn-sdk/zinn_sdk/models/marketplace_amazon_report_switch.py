from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_amazon_report_switch_listings import MarketplaceAmazonReportSwitchListings


T = TypeVar("T", bound="MarketplaceAmazonReportSwitch")


@_attrs_define
class MarketplaceAmazonReportSwitch:
    """s1014 L69 (docs/1068 §4) — the Amazon-report upload switch.

    Attributes:
        enabled (bool):
        changed_by (str):
        changed_at (datetime.datetime | None):
        listings (MarketplaceAmazonReportSwitchListings): Amazon FBA listings by state.
    """

    enabled: bool
    changed_by: str
    changed_at: datetime.datetime | None
    listings: MarketplaceAmazonReportSwitchListings
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        changed_by = self.changed_by

        changed_at: None | str
        if isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        listings = self.listings.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "changed_by": changed_by,
                "changed_at": changed_at,
                "listings": listings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_amazon_report_switch_listings import MarketplaceAmazonReportSwitchListings  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        changed_by = d.pop("changed_by")

        def _parse_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        changed_at = _parse_changed_at(d.pop("changed_at"))

        listings = MarketplaceAmazonReportSwitchListings.from_dict(d.pop("listings"))

        marketplace_amazon_report_switch = cls(
            enabled=enabled,
            changed_by=changed_by,
            changed_at=changed_at,
            listings=listings,
        )

        marketplace_amazon_report_switch.additional_properties = d
        return marketplace_amazon_report_switch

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
