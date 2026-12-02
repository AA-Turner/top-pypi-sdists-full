from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TldSuppressionUpdate")


@_attrs_define
class TldSuppressionUpdate:
    """
    Attributes:
        suppressed (bool): `true` takes the extension off the shelf, `false` puts it back. Required and absolute — this
            is a switch, and a body where "absent" meant "leave it" would make an accidental empty save look like a
            successful one.
        reason (str | Unset): Why, for whoever asks next. Staff-only, cleared when the extension is resumed — a stale
            "abuse incident" note on a TLD that is back on sale reads as a live warning. The audit log keeps the history.
            Default: ''.
    """

    suppressed: bool
    reason: str | Unset = ""
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        suppressed = self.suppressed

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "suppressed": suppressed,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        suppressed = d.pop("suppressed")

        reason = d.pop("reason", UNSET)

        tld_suppression_update = cls(
            suppressed=suppressed,
            reason=reason,
        )

        tld_suppression_update.additional_properties = d
        return tld_suppression_update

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
