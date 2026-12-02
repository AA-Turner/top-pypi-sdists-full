from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.reseller_edge_vendor_ref import ResellerEdgeVendorRef


T = TypeVar("T", bound="ResellerEdgePolicyWrite")


@_attrs_define
class ResellerEdgePolicyWrite:
    """
    Attributes:
        disabled (list[ResellerEdgeVendorRef]): The **complete** set of networks to turn off. Anything absent is turned
            on, so send the full state rather than a change — two screens open at once cannot then leave a switch behind.
            Naming a network your pool does not serve is refused rather than ignored.
    """

    disabled: list[ResellerEdgeVendorRef]

    def to_dict(self) -> dict[str, Any]:
        disabled = []
        for disabled_item_data in self.disabled:
            disabled_item = disabled_item_data.to_dict()
            disabled.append(disabled_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "disabled": disabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_edge_vendor_ref import ResellerEdgeVendorRef  # noqa: PLC0415

        d = dict(src_dict)
        disabled = []
        _disabled = d.pop("disabled")
        for disabled_item_data in _disabled:
            disabled_item = ResellerEdgeVendorRef.from_dict(disabled_item_data)

            disabled.append(disabled_item)

        reseller_edge_policy_write = cls(
            disabled=disabled,
        )

        return reseller_edge_policy_write
