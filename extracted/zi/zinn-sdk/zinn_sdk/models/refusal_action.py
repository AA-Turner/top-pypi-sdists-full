from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RefusalAction")


@_attrs_define
class RefusalAction:
    """P1-122: the way forward a limit, quota, allowance or not-on-plan refusal offers, present only on such a refusal and
    never for a reseller's client (whose panel must not show our pages). `label_key` is a catalogue key the client
    renders like `key`; `target` is an in-app dashboard path (always starts with `/`) where the limit is lifted. MCP and
    the CLI may show it as a link into the dashboard. A target may name the subject of the refusal (r62: `/sites/<site
    id>/plan` for a plan on another product line or infrastructure, where the site move is offered), always filled in;
    with no subject known it falls back to a general page (`/sites`).

        Attributes:
            label_key (str):  Example: refusal.action.changePlan.
            target (str):  Example: /billing/plan.
    """

    label_key: str
    target: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label_key = self.label_key

        target = self.target

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label_key": label_key,
                "target": target,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label_key = d.pop("label_key")

        target = d.pop("target")

        refusal_action = cls(
            label_key=label_key,
            target=target,
        )

        refusal_action.additional_properties = d
        return refusal_action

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
