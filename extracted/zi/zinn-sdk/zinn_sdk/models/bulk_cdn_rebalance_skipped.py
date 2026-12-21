from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BulkCdnRebalanceSkipped")


@_attrs_define
class BulkCdnRebalanceSkipped:
    """Sites not in the plan, by reason - `not_pool` (own CDN account, passthrough, the host's edge, or a network the plan
    does not include), `no_edge` (no edge yet), `no_other_network` (shares an account but its plan offers no other
    network).

    """

    additional_properties: dict[str, int] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        bulk_cdn_rebalance_skipped = cls()

        bulk_cdn_rebalance_skipped.additional_properties = d
        return bulk_cdn_rebalance_skipped

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> int:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: int) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
