from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayoutMarkSent")


@_attrs_define
class MarketplacePayoutMarkSent:
    """
    Attributes:
        external_ref (str): The reference the transfer carries — a bank reference, a PayPal batch id, a transaction
            hash. REQUIRED: there is no provider callback behind a hand-sent payout, so this is the only record that the
            money left.
        note (str | Unset): Optional operator note, replacing the runner's own.
    """

    external_ref: str
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        external_ref = self.external_ref

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "external_ref": external_ref,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        external_ref = d.pop("external_ref")

        note = d.pop("note", UNSET)

        marketplace_payout_mark_sent = cls(
            external_ref=external_ref,
            note=note,
        )

        marketplace_payout_mark_sent.additional_properties = d
        return marketplace_payout_mark_sent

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
