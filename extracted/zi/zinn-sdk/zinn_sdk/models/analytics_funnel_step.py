from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AnalyticsFunnelStep")


@_attrs_define
class AnalyticsFunnelStep:
    """One step, counted in PEOPLE rather than events, and reported TWICE because the two counts answer different
    questions. `people` is **reach** — did this at all in the window, counted independently of every other step.
    `ordered_people` is the **funnel** — did this having already done every step above it, in order.
    Only `people` existed until W39-U (D19038), and the console charted it as a funnel with a column headed "Of everyone
    who landed". Measured on production 2026-09-03 it read `Chose a plan 1` above `Viewed pricing 0`, and `Paid 2` above
    `Placed the order 0` — a later step larger than an earlier one, twice, which is not a conversion anomaly but the
    arithmetic saying the numbers were never a subset chain. `ordered_people` is monotonically non-increasing by
    construction; `people` is not and was never meant to be.

        Attributes:
            key (str): The event name — `page_viewed`, `plan_cta_clicked`, `purchase`, …
            label (str):
            people (int): Distinct people who did this step at all, independent of the others.
            ordered_people (int): Distinct people who did this step having already completed every step above it in order,
                within 30 days. `0` on a sliced breakdown, which reports reach only — read it beside `people`, never alone.
    """

    key: str
    label: str
    people: int
    ordered_people: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        label = self.label

        people = self.people

        ordered_people = self.ordered_people

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label": label,
                "people": people,
                "ordered_people": ordered_people,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        label = d.pop("label")

        people = d.pop("people")

        ordered_people = d.pop("ordered_people")

        analytics_funnel_step = cls(
            key=key,
            label=label,
            people=people,
            ordered_people=ordered_people,
        )

        analytics_funnel_step.additional_properties = d
        return analytics_funnel_step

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
