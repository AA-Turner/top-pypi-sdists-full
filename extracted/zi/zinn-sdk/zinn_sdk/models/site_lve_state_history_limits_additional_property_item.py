from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteLveStateHistoryLimitsAdditionalPropertyItem")


@_attrs_define
class SiteLveStateHistoryLimitsAdditionalPropertyItem:
    """
    Attributes:
        at (datetime.datetime):
        faults (float): Denials in that step. Non-zero means the site was actively throttled — for `ep`, that a visitor
            saw `508`.
    """

    at: datetime.datetime
    faults: float

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        faults = self.faults

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "at": at,
                "faults": faults,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        faults = d.pop("faults")

        site_lve_state_history_limits_additional_property_item = cls(
            at=at,
            faults=faults,
        )

        return site_lve_state_history_limits_additional_property_item
