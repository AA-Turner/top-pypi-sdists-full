from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_payout_automation import MarketplacePayoutAutomation
    from ..models.marketplace_payout_ceilings import MarketplacePayoutCeilings
    from ..models.marketplace_payout_rail import MarketplacePayoutRail


T = TypeVar("T", bound="MarketplacePayoutSettings")


@_attrs_define
class MarketplacePayoutSettings:
    """
    Attributes:
        ceilings (MarketplacePayoutCeilings):
        rails (list[MarketplacePayoutRail]):
        automation (MarketplacePayoutAutomation | Unset): The automatic payout run's business numbers (slice 2, owner
            ruling 2026-10-25) — one row, edited here with the change audit-logged, never a deploy.
    """

    ceilings: MarketplacePayoutCeilings
    rails: list[MarketplacePayoutRail]
    automation: MarketplacePayoutAutomation | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ceilings = self.ceilings.to_dict()

        rails = []
        for rails_item_data in self.rails:
            rails_item = rails_item_data.to_dict()
            rails.append(rails_item)

        automation: dict[str, Any] | Unset = UNSET
        if not isinstance(self.automation, Unset):
            automation = self.automation.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ceilings": ceilings,
                "rails": rails,
            }
        )
        if automation is not UNSET:
            field_dict["automation"] = automation

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_payout_automation import MarketplacePayoutAutomation  # noqa: PLC0415
        from ..models.marketplace_payout_ceilings import MarketplacePayoutCeilings  # noqa: PLC0415
        from ..models.marketplace_payout_rail import MarketplacePayoutRail  # noqa: PLC0415

        d = dict(src_dict)
        ceilings = MarketplacePayoutCeilings.from_dict(d.pop("ceilings"))

        rails = []
        _rails = d.pop("rails")
        for rails_item_data in _rails:
            rails_item = MarketplacePayoutRail.from_dict(rails_item_data)

            rails.append(rails_item)

        _automation = d.pop("automation", UNSET)
        automation: MarketplacePayoutAutomation | Unset
        if isinstance(_automation, Unset):
            automation = UNSET
        else:
            automation = MarketplacePayoutAutomation.from_dict(_automation)

        marketplace_payout_settings = cls(
            ceilings=ceilings,
            rails=rails,
            automation=automation,
        )

        marketplace_payout_settings.additional_properties = d
        return marketplace_payout_settings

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
