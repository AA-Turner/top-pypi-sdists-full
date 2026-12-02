from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsTrackingCheckRecoveryConfirm")


@_attrs_define
class AdsTrackingCheckRecoveryConfirm:
    """
    Attributes:
        checked (int | Unset):
        confirmed (int | Unset):
        refused (int | Unset):
        held (int | Unset):
        waiting (int | Unset):
        partial (int | Unset):
        again (int | Unset):
        undecided (int | Unset):
        refunded (int | Unset):
        unreadable (int | Unset):
    """

    checked: int | Unset = UNSET
    confirmed: int | Unset = UNSET
    refused: int | Unset = UNSET
    held: int | Unset = UNSET
    waiting: int | Unset = UNSET
    partial: int | Unset = UNSET
    again: int | Unset = UNSET
    undecided: int | Unset = UNSET
    refunded: int | Unset = UNSET
    unreadable: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        checked = self.checked

        confirmed = self.confirmed

        refused = self.refused

        held = self.held

        waiting = self.waiting

        partial = self.partial

        again = self.again

        undecided = self.undecided

        refunded = self.refunded

        unreadable = self.unreadable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if checked is not UNSET:
            field_dict["checked"] = checked
        if confirmed is not UNSET:
            field_dict["confirmed"] = confirmed
        if refused is not UNSET:
            field_dict["refused"] = refused
        if held is not UNSET:
            field_dict["held"] = held
        if waiting is not UNSET:
            field_dict["waiting"] = waiting
        if partial is not UNSET:
            field_dict["partial"] = partial
        if again is not UNSET:
            field_dict["again"] = again
        if undecided is not UNSET:
            field_dict["undecided"] = undecided
        if refunded is not UNSET:
            field_dict["refunded"] = refunded
        if unreadable is not UNSET:
            field_dict["unreadable"] = unreadable

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        checked = d.pop("checked", UNSET)

        confirmed = d.pop("confirmed", UNSET)

        refused = d.pop("refused", UNSET)

        held = d.pop("held", UNSET)

        waiting = d.pop("waiting", UNSET)

        partial = d.pop("partial", UNSET)

        again = d.pop("again", UNSET)

        undecided = d.pop("undecided", UNSET)

        refunded = d.pop("refunded", UNSET)

        unreadable = d.pop("unreadable", UNSET)

        ads_tracking_check_recovery_confirm = cls(
            checked=checked,
            confirmed=confirmed,
            refused=refused,
            held=held,
            waiting=waiting,
            partial=partial,
            again=again,
            undecided=undecided,
            refunded=refunded,
            unreadable=unreadable,
        )

        ads_tracking_check_recovery_confirm.additional_properties = d
        return ads_tracking_check_recovery_confirm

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
