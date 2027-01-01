from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.shared_failure_signals_item import SharedFailureSignalsItem
from typing import cast






T = TypeVar("T", bound="SharedFailure")



@_attrs_define
class SharedFailure:
    """ What every forge failing together says about where the fault is (Dashboard.sharedFailure). Facts only, read from
    each forge's `failure` and never from error text.

        Attributes:
            looks_local (bool): True only when every forge's failure carries a signal, so the cause looks like this server's
                side. It says "looks", not "is": a shared timeout can still be a network path outside the host.
            signals (list[SharedFailureSignalsItem]): The distinct signals across the forges, in the order listed in the
                items. Empty when no forge's failure carries one.
     """

    looks_local: bool
    signals: list[SharedFailureSignalsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        looks_local = self.looks_local

        signals = []
        for signals_item_data in self.signals:
            signals_item = signals_item_data.value
            signals.append(signals_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "looksLocal": looks_local,
            "signals": signals,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        looks_local = d.pop("looksLocal")

        signals = []
        _signals = d.pop("signals")
        for signals_item_data in (_signals):
            signals_item = SharedFailureSignalsItem(signals_item_data)



            signals.append(signals_item)


        shared_failure = cls(
            looks_local=looks_local,
            signals=signals,
        )


        shared_failure.additional_properties = d
        return shared_failure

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
