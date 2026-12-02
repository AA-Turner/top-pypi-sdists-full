from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DunningStep")


@_attrs_define
class DunningStep:
    """One rung of a dunning ladder. Validated server-side by `billing.dunning.validate_steps` on every write path — this
    schema establishes the field names, not the rules.

        Attributes:
            action (str): What this rung does. One of the platform's dunning actions.
            after_days (int): Days after the PREVIOUS rung, not after the start. The ladder's total is bounded server-side
                so a mis-typed figure cannot chase someone for years.
            event_type (str): The event this rung emits. Must exist in the event catalog **and** have a notification
                template — otherwise the rung fires and the customer is told nothing.
            grace_days (int | Unset): Extra days the customer is told they have. Must not exceed the gap to the next rung,
                or the deadline the customer is given is not the deadline. Default: 0.
            note (str | Unset): A reseller's own words for this rung, rendered as its own paragraph in the email.
                Deliberately NOT translated - it is the reseller writing to their own customers, in the language they do
                business in, and the surrounding copy stays localized into all 58 locales. What a reseller cannot do is rewrite
                the sentence that states what the system will actually do.
    """

    action: str
    after_days: int
    event_type: str
    grace_days: int | Unset = 0
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action

        after_days = self.after_days

        event_type = self.event_type

        grace_days = self.grace_days

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "after_days": after_days,
                "event_type": event_type,
            }
        )
        if grace_days is not UNSET:
            field_dict["grace_days"] = grace_days
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = d.pop("action")

        after_days = d.pop("after_days")

        event_type = d.pop("event_type")

        grace_days = d.pop("grace_days", UNSET)

        note = d.pop("note", UNSET)

        dunning_step = cls(
            action=action,
            after_days=after_days,
            event_type=event_type,
            grace_days=grace_days,
            note=note,
        )

        dunning_step.additional_properties = d
        return dunning_step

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
