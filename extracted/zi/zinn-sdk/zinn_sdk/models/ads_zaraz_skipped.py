from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_zaraz_skipped_reason import AdsZarazSkippedReason

T = TypeVar("T", bound="AdsZarazSkipped")


@_attrs_define
class AdsZarazSkipped:
    """
    Attributes:
        network (str):
        reason (AdsZarazSkippedReason):
    """

    network: str
    reason: AdsZarazSkippedReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        network = self.network

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "network": network,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        network = d.pop("network")

        reason = AdsZarazSkippedReason(d.pop("reason"))

        ads_zaraz_skipped = cls(
            network=network,
            reason=reason,
        )

        ads_zaraz_skipped.additional_properties = d
        return ads_zaraz_skipped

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
