from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_payout_automation import MarketplacePayoutAutomation
    from ..models.marketplace_payout_ceilings_update_rails_item import MarketplacePayoutCeilingsUpdateRailsItem


T = TypeVar("T", bound="MarketplacePayoutCeilingsUpdate")


@_attrs_define
class MarketplacePayoutCeilingsUpdate:
    """Any of the fields. Whole minor units — 500000 is $5,000. `automation` edits the automation row; `rails` edits each
    rail's LIVE SWITCH (`payout_mode`) and fee rows — ⚖️ a cash rail goes `automated` only after its staff test payout
    succeeded (owner, 2026-10-25).

        Attributes:
            per_payout_minor (int | Unset):
            per_run_minor (int | Unset):
            automation (MarketplacePayoutAutomation | Unset): The automatic payout run's business numbers (slice 2, owner
                ruling 2026-10-25) — one row, edited here with the change audit-logged, never a deploy.
            rails (list[MarketplacePayoutCeilingsUpdateRailsItem] | Unset):
    """

    per_payout_minor: int | Unset = UNSET
    per_run_minor: int | Unset = UNSET
    automation: MarketplacePayoutAutomation | Unset = UNSET
    rails: list[MarketplacePayoutCeilingsUpdateRailsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        per_payout_minor = self.per_payout_minor

        per_run_minor = self.per_run_minor

        automation: dict[str, Any] | Unset = UNSET
        if not isinstance(self.automation, Unset):
            automation = self.automation.to_dict()

        rails: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.rails, Unset):
            rails = []
            for rails_item_data in self.rails:
                rails_item = rails_item_data.to_dict()
                rails.append(rails_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if per_payout_minor is not UNSET:
            field_dict["per_payout_minor"] = per_payout_minor
        if per_run_minor is not UNSET:
            field_dict["per_run_minor"] = per_run_minor
        if automation is not UNSET:
            field_dict["automation"] = automation
        if rails is not UNSET:
            field_dict["rails"] = rails

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_payout_automation import MarketplacePayoutAutomation  # noqa: PLC0415
        from ..models.marketplace_payout_ceilings_update_rails_item import MarketplacePayoutCeilingsUpdateRailsItem  # noqa: PLC0415

        d = dict(src_dict)
        per_payout_minor = d.pop("per_payout_minor", UNSET)

        per_run_minor = d.pop("per_run_minor", UNSET)

        _automation = d.pop("automation", UNSET)
        automation: MarketplacePayoutAutomation | Unset
        if isinstance(_automation, Unset):
            automation = UNSET
        else:
            automation = MarketplacePayoutAutomation.from_dict(_automation)

        _rails = d.pop("rails", UNSET)
        rails: list[MarketplacePayoutCeilingsUpdateRailsItem] | Unset = UNSET
        if _rails is not UNSET:
            rails = []
            for rails_item_data in _rails:
                rails_item = MarketplacePayoutCeilingsUpdateRailsItem.from_dict(rails_item_data)

                rails.append(rails_item)

        marketplace_payout_ceilings_update = cls(
            per_payout_minor=per_payout_minor,
            per_run_minor=per_run_minor,
            automation=automation,
            rails=rails,
        )

        marketplace_payout_ceilings_update.additional_properties = d
        return marketplace_payout_ceilings_update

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
