from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.trial_milestone_kind import TrialMilestoneKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="TrialMilestone")


@_attrs_define
class TrialMilestone:
    """
    Attributes:
        kind (TrialMilestoneKind): `site_live` = the first site was BUILT and answers at its address, which may be the
            preview address we minted; `site_live_own_domain` = the customer's OWN domain was observed reaching us (owner
            1108#19).
        at (datetime.datetime):
        count (int):
        address (str | Unset): The address it happened at (`site_live` and `site_live_own_domain` only).
        preview (bool | Unset): True when `address` is one of our preview addresses, not the customer's domain.
    """

    kind: TrialMilestoneKind
    at: datetime.datetime
    count: int
    address: str | Unset = UNSET
    preview: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        at = self.at.isoformat()

        count = self.count

        address = self.address

        preview = self.preview

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "at": at,
                "count": count,
            }
        )
        if address is not UNSET:
            field_dict["address"] = address
        if preview is not UNSET:
            field_dict["preview"] = preview

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = TrialMilestoneKind(d.pop("kind"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        count = d.pop("count")

        address = d.pop("address", UNSET)

        preview = d.pop("preview", UNSET)

        trial_milestone = cls(
            kind=kind,
            at=at,
            count=count,
            address=address,
            preview=preview,
        )

        trial_milestone.additional_properties = d
        return trial_milestone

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
