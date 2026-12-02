from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_rule_run_state import AdsRuleRunState
from ..models.ads_rule_run_trigger import AdsRuleRunTrigger

if TYPE_CHECKING:
    from ..models.ads_rule_run_items_item import AdsRuleRunItemsItem


T = TypeVar("T", bound="AdsRuleRun")


@_attrs_define
class AdsRuleRun:
    """
    Attributes:
        id (UUID):
        rule_id (UUID):
        started_at (datetime.datetime):
        finished_at (datetime.datetime | None):
        trigger (AdsRuleRunTrigger):
        state (AdsRuleRunState):
        reason (str): Why a run was skipped or failed (disabled, notInGoodStanding, killed, staleData, currency,
            needsReconnect, …).
        checked (int):
        matched (int):
        applied (int):
        queued (int):
        refused (int):
        items (list[AdsRuleRunItemsItem]):
    """

    id: UUID
    rule_id: UUID
    started_at: datetime.datetime
    finished_at: datetime.datetime | None
    trigger: AdsRuleRunTrigger
    state: AdsRuleRunState
    reason: str
    checked: int
    matched: int
    applied: int
    queued: int
    refused: int
    items: list[AdsRuleRunItemsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        rule_id = str(self.rule_id)

        started_at = self.started_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        trigger = self.trigger.value

        state = self.state.value

        reason = self.reason

        checked = self.checked

        matched = self.matched

        applied = self.applied

        queued = self.queued

        refused = self.refused

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "rule_id": rule_id,
                "started_at": started_at,
                "finished_at": finished_at,
                "trigger": trigger,
                "state": state,
                "reason": reason,
                "checked": checked,
                "matched": matched,
                "applied": applied,
                "queued": queued,
                "refused": refused,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_rule_run_items_item import AdsRuleRunItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        rule_id = UUID(d.pop("rule_id"))

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        trigger = AdsRuleRunTrigger(d.pop("trigger"))

        state = AdsRuleRunState(d.pop("state"))

        reason = d.pop("reason")

        checked = d.pop("checked")

        matched = d.pop("matched")

        applied = d.pop("applied")

        queued = d.pop("queued")

        refused = d.pop("refused")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdsRuleRunItemsItem.from_dict(items_item_data)

            items.append(items_item)

        ads_rule_run = cls(
            id=id,
            rule_id=rule_id,
            started_at=started_at,
            finished_at=finished_at,
            trigger=trigger,
            state=state,
            reason=reason,
            checked=checked,
            matched=matched,
            applied=applied,
            queued=queued,
            refused=refused,
            items=items,
        )

        ads_rule_run.additional_properties = d
        return ads_rule_run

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
