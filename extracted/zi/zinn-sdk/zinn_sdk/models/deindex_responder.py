from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="DeindexResponder")


@_attrs_define
class DeindexResponder:
    """
    Attributes:
        group_id (UUID):
        enabled (bool):
        wait_days (int): Days of "not indexed" free readings in a row before it acts.
        checks_per_day (int): The most paid second checks a suspect site gets in a day.
        page_allowance (int): How many sites the organisation's responders watch: the sum of its live Deindex Responder
            packs (0 = none bought, nothing is watched).
    """

    group_id: UUID
    enabled: bool
    wait_days: int
    checks_per_day: int
    page_allowance: int

    def to_dict(self) -> dict[str, Any]:
        group_id = str(self.group_id)

        enabled = self.enabled

        wait_days = self.wait_days

        checks_per_day = self.checks_per_day

        page_allowance = self.page_allowance

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "group_id": group_id,
                "enabled": enabled,
                "wait_days": wait_days,
                "checks_per_day": checks_per_day,
                "page_allowance": page_allowance,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        group_id = UUID(d.pop("group_id"))

        enabled = d.pop("enabled")

        wait_days = d.pop("wait_days")

        checks_per_day = d.pop("checks_per_day")

        page_allowance = d.pop("page_allowance")

        deindex_responder = cls(
            group_id=group_id,
            enabled=enabled,
            wait_days=wait_days,
            checks_per_day=checks_per_day,
            page_allowance=page_allowance,
        )

        return deindex_responder
