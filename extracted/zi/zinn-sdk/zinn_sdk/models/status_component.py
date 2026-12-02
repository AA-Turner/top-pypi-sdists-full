from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_component_group import StatusComponentGroup

T = TypeVar("T", bound="StatusComponent")


@_attrs_define
class StatusComponent:
    """One row on the public status board. ⛔ §2.6 — an `Upstream` row is a capability the customer would recognise ("Email
    delivery"), never the supplier behind it.

        Attributes:
            id (str):  Example: up-email.
            label (str):  Example: Email delivery.
            group (StatusComponentGroup):
            upstream (bool): Whether this capability is supplied to us rather than run by us.
    """

    id: str
    label: str
    group: StatusComponentGroup
    upstream: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        label = self.label

        group = self.group.value

        upstream = self.upstream

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "group": group,
                "upstream": upstream,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        label = d.pop("label")

        group = StatusComponentGroup(d.pop("group"))

        upstream = d.pop("upstream")

        status_component = cls(
            id=id,
            label=label,
            group=group,
            upstream=upstream,
        )

        status_component.additional_properties = d
        return status_component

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
