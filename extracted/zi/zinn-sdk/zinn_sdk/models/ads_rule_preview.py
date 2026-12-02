from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_rule_preview_firings_item import AdsRulePreviewFiringsItem
    from ..models.ads_rule_preview_held_item import AdsRulePreviewHeldItem


T = TypeVar("T", bound="AdsRulePreview")


@_attrs_define
class AdsRulePreview:
    """
    Attributes:
        days (int):
        from_ (datetime.date):
        to (datetime.date):
        currency (str):
        campaigns_checked (int):
        stale (bool):
        latest_day (datetime.date | None):
        firings (list[AdsRulePreviewFiringsItem]):
        held (list[AdsRulePreviewHeldItem]):
    """

    days: int
    from_: datetime.date
    to: datetime.date
    currency: str
    campaigns_checked: int
    stale: bool
    latest_day: datetime.date | None
    firings: list[AdsRulePreviewFiringsItem]
    held: list[AdsRulePreviewHeldItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        from_ = self.from_.isoformat()

        to = self.to.isoformat()

        currency = self.currency

        campaigns_checked = self.campaigns_checked

        stale = self.stale

        latest_day: None | str
        if isinstance(self.latest_day, datetime.date):
            latest_day = self.latest_day.isoformat()
        else:
            latest_day = self.latest_day

        firings = []
        for firings_item_data in self.firings:
            firings_item = firings_item_data.to_dict()
            firings.append(firings_item)

        held = []
        for held_item_data in self.held:
            held_item = held_item_data.to_dict()
            held.append(held_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "from": from_,
                "to": to,
                "currency": currency,
                "campaigns_checked": campaigns_checked,
                "stale": stale,
                "latest_day": latest_day,
                "firings": firings,
                "held": held,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_rule_preview_firings_item import AdsRulePreviewFiringsItem  # noqa: PLC0415
        from ..models.ads_rule_preview_held_item import AdsRulePreviewHeldItem  # noqa: PLC0415

        d = dict(src_dict)
        days = d.pop("days")

        from_ = datetime.date.fromisoformat(d.pop("from"))

        to = datetime.date.fromisoformat(d.pop("to"))

        currency = d.pop("currency")

        campaigns_checked = d.pop("campaigns_checked")

        stale = d.pop("stale")

        def _parse_latest_day(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                latest_day_type_0 = datetime.date.fromisoformat(data)

                return latest_day_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        latest_day = _parse_latest_day(d.pop("latest_day"))

        firings = []
        _firings = d.pop("firings")
        for firings_item_data in _firings:
            firings_item = AdsRulePreviewFiringsItem.from_dict(firings_item_data)

            firings.append(firings_item)

        held = []
        _held = d.pop("held")
        for held_item_data in _held:
            held_item = AdsRulePreviewHeldItem.from_dict(held_item_data)

            held.append(held_item)

        ads_rule_preview = cls(
            days=days,
            from_=from_,
            to=to,
            currency=currency,
            campaigns_checked=campaigns_checked,
            stale=stale,
            latest_day=latest_day,
            firings=firings,
            held=held,
        )

        ads_rule_preview.additional_properties = d
        return ads_rule_preview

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
