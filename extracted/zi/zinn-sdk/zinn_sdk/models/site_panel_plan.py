from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SitePanelPlan")


@_attrs_define
class SitePanelPlan:
    """The governing subscription's name and renewal date. ⛔ **Empty when nothing governs this site** — a staff-assigned or
    trial site — rather than a fabricated "Free" plan, which would put a word on a customer's dashboard that appears on
    no invoice they have received.

        Attributes:
            name (str | Unset):  Example: PBN 25.
            renews_on (str | Unset): Already formatted for the requested locale. ⛔ Not ISO-8601: the plugin has no calendar
                and no locale data, so `2026-11-30` would be shown unchanged to a customer whose country writes `30.11.2026`.
    """

    name: str | Unset = UNSET
    renews_on: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        renews_on = self.renews_on

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if renews_on is not UNSET:
            field_dict["renews_on"] = renews_on

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        renews_on = d.pop("renews_on", UNSET)

        site_panel_plan = cls(
            name=name,
            renews_on=renews_on,
        )

        return site_panel_plan
