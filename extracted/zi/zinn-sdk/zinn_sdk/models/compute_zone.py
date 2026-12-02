from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeZone")


@_attrs_define
class ComputeZone:
    """One data centre a machine can be placed in.

    Attributes:
        id (str): The Zinn® location id (a city, e.g. `falkenstein`; a further data centre in a city `london-2`; a
            dedicated pool `falkenstein-dedi`), never the supplier's zone code; an order sends it back as given.
        label (str): The place's display name (city and country); never a supplier zone code.
    """

    id: str
    label: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        label = self.label

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "label": label,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        label = d.pop("label")

        compute_zone = cls(
            id=id,
            label=label,
        )

        return compute_zone
