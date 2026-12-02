from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsOutcomesRetracted")


@_attrs_define
class AdsOutcomesRetracted:
    """
    Attributes:
        retracted (int): Already uploaded; a retraction is queued for the network.
        withheld (int): Not uploaded yet; it never will be.
        already (int): Withdrawn or refunded before; nothing new.
        not_found (int): No outcome with that kind and id on this connection.
        push_started (bool): Whether an upload run was started to send the retractions now.
    """

    retracted: int
    withheld: int
    already: int
    not_found: int
    push_started: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        retracted = self.retracted

        withheld = self.withheld

        already = self.already

        not_found = self.not_found

        push_started = self.push_started

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "retracted": retracted,
                "withheld": withheld,
                "already": already,
                "not_found": not_found,
                "push_started": push_started,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        retracted = d.pop("retracted")

        withheld = d.pop("withheld")

        already = d.pop("already")

        not_found = d.pop("not_found")

        push_started = d.pop("push_started")

        ads_outcomes_retracted = cls(
            retracted=retracted,
            withheld=withheld,
            already=already,
            not_found=not_found,
            push_started=push_started,
        )

        ads_outcomes_retracted.additional_properties = d
        return ads_outcomes_retracted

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
