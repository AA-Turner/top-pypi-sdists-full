from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_rule_run_items_item_outcome import AdsRuleRunItemsItemOutcome

T = TypeVar("T", bound="AdsRuleRunItemsItem")


@_attrs_define
class AdsRuleRunItemsItem:
    """
    Attributes:
        campaign_id (str):
        campaign (str):
        value (int):
        outcome (AdsRuleRunItemsItemOutcome):
        reason (str):
        change_id (None | UUID):
    """

    campaign_id: str
    campaign: str
    value: int
    outcome: AdsRuleRunItemsItemOutcome
    reason: str
    change_id: None | UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = self.campaign_id

        campaign = self.campaign

        value = self.value

        outcome = self.outcome.value

        reason = self.reason

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "value": value,
                "outcome": outcome,
                "reason": reason,
                "change_id": change_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        value = d.pop("value")

        outcome = AdsRuleRunItemsItemOutcome(d.pop("outcome"))

        reason = d.pop("reason")

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        ads_rule_run_items_item = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            value=value,
            outcome=outcome,
            reason=reason,
            change_id=change_id,
        )

        ads_rule_run_items_item.additional_properties = d
        return ads_rule_run_items_item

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
