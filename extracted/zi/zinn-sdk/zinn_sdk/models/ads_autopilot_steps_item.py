from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_autopilot_steps_item_mode import AdsAutopilotStepsItemMode
from ..models.ads_autopilot_steps_item_step import AdsAutopilotStepsItemStep

T = TypeVar("T", bound="AdsAutopilotStepsItem")


@_attrs_define
class AdsAutopilotStepsItem:
    """
    Attributes:
        step (AdsAutopilotStepsItemStep): `compare_page`: a competitor ad moved onto the customer's own comparison page
            for its rival, under the `ads` mode.
        ledger (str): The Zinn® Ads feature id that brought the step to customers.
        classes (list[str]): The action classes (modes) that govern its writes.
        mode (AdsAutopilotStepsItemMode): The account's mode for the step. `goals` is approve-first always: `auto` on
            its `conversions` class still queues each change, so it reads `approve`.
        does (str): What the step does, in one line (English; the dashboard shows its own translated copy).
    """

    step: AdsAutopilotStepsItemStep
    ledger: str
    classes: list[str]
    mode: AdsAutopilotStepsItemMode
    does: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        step = self.step.value

        ledger = self.ledger

        classes = self.classes

        mode = self.mode.value

        does = self.does

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "step": step,
                "ledger": ledger,
                "classes": classes,
                "mode": mode,
                "does": does,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        step = AdsAutopilotStepsItemStep(d.pop("step"))

        ledger = d.pop("ledger")

        classes = cast(list[str], d.pop("classes"))

        mode = AdsAutopilotStepsItemMode(d.pop("mode"))

        does = d.pop("does")

        ads_autopilot_steps_item = cls(
            step=step,
            ledger=ledger,
            classes=classes,
            mode=mode,
            does=does,
        )

        ads_autopilot_steps_item.additional_properties = d
        return ads_autopilot_steps_item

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
