from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_brief_unlaunch_items_item_state import AdsBriefUnlaunchItemsItemState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsBriefUnlaunchItemsItem")


@_attrs_define
class AdsBriefUnlaunchItemsItem:
    """
    Attributes:
        change_id (UUID):
        network (str):
        campaign (str): The network's campaign id, or empty.
        state (AdsBriefUnlaunchItemsItemState): Done states: `cancelled` (was pending, rejected by Unlaunch),
            `not_created` (rejected, refused or failed before Unlaunch), `gone` (undone), `no_campaign` (applied, created no
            campaign), `paused`. Not yet done: `pending`, `in_flight` (being applied), `pausing` (its pause waits for
            approval), `pause_rejected`, `pause_failed` (asking again proposes it again). A preview also shows `will_cancel`
            and `will_pause`.
        pause_change_id (str | Unset): The approve-first pause change, or empty.
    """

    change_id: UUID
    network: str
    campaign: str
    state: AdsBriefUnlaunchItemsItemState
    pause_change_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        change_id = str(self.change_id)

        network = self.network

        campaign = self.campaign

        state = self.state.value

        pause_change_id = self.pause_change_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "change_id": change_id,
                "network": network,
                "campaign": campaign,
                "state": state,
            }
        )
        if pause_change_id is not UNSET:
            field_dict["pause_change_id"] = pause_change_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        change_id = UUID(d.pop("change_id"))

        network = d.pop("network")

        campaign = d.pop("campaign")

        state = AdsBriefUnlaunchItemsItemState(d.pop("state"))

        pause_change_id = d.pop("pause_change_id", UNSET)

        ads_brief_unlaunch_items_item = cls(
            change_id=change_id,
            network=network,
            campaign=campaign,
            state=state,
            pause_change_id=pause_change_id,
        )

        ads_brief_unlaunch_items_item.additional_properties = d
        return ads_brief_unlaunch_items_item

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
