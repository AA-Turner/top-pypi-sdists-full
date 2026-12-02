from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.support_guard_event import SupportGuardEvent
    from ..models.support_sender_block import SupportSenderBlock
    from ..models.support_spam_guard_limits import SupportSpamGuardLimits


T = TypeVar("T", bound="SupportSpamGuard")


@_attrs_define
class SupportSpamGuard:
    """
    Attributes:
        events (list[SupportGuardEvent]):
        blocks (list[SupportSenderBlock]):
        limits (SupportSpamGuardLimits):
        durations_hours (list[int | None]):
    """

    events: list[SupportGuardEvent]
    blocks: list[SupportSenderBlock]
    limits: SupportSpamGuardLimits
    durations_hours: list[int | None]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        events = []
        for events_item_data in self.events:
            events_item = events_item_data.to_dict()
            events.append(events_item)

        blocks = []
        for blocks_item_data in self.blocks:
            blocks_item = blocks_item_data.to_dict()
            blocks.append(blocks_item)

        limits = self.limits.to_dict()

        durations_hours = []
        for durations_hours_item_data in self.durations_hours:
            durations_hours_item: int | None
            durations_hours_item = durations_hours_item_data
            durations_hours.append(durations_hours_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "events": events,
                "blocks": blocks,
                "limits": limits,
                "durations_hours": durations_hours,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.support_guard_event import SupportGuardEvent  # noqa: PLC0415
        from ..models.support_sender_block import SupportSenderBlock  # noqa: PLC0415
        from ..models.support_spam_guard_limits import SupportSpamGuardLimits  # noqa: PLC0415

        d = dict(src_dict)
        events = []
        _events = d.pop("events")
        for events_item_data in _events:
            events_item = SupportGuardEvent.from_dict(events_item_data)

            events.append(events_item)

        blocks = []
        _blocks = d.pop("blocks")
        for blocks_item_data in _blocks:
            blocks_item = SupportSenderBlock.from_dict(blocks_item_data)

            blocks.append(blocks_item)

        limits = SupportSpamGuardLimits.from_dict(d.pop("limits"))

        durations_hours = []
        _durations_hours = d.pop("durations_hours")
        for durations_hours_item_data in _durations_hours:

            def _parse_durations_hours_item(data: object) -> int | None:
                if data is None:
                    return data
                return cast(int | None, data)

            durations_hours_item = _parse_durations_hours_item(durations_hours_item_data)

            durations_hours.append(durations_hours_item)

        support_spam_guard = cls(
            events=events,
            blocks=blocks,
            limits=limits,
            durations_hours=durations_hours,
        )

        support_spam_guard.additional_properties = d
        return support_spam_guard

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
