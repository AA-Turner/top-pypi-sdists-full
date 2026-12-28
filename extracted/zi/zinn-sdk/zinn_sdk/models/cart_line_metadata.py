from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CartLineMetadata")


@_attrs_define
class CartLineMetadata:
    """The line's configuration. On a `compute_server` line it is the order config, and its `spec` is the opaque `sz-…`
    size id — never the supplier's machine code (SUPPLYCHK: server suppliers are never shown to customers). **:** on a
    storage or bandwidth pack `extra` line for a site whose plan renews before a full month, `prorated` is `{list_minor,
    renews_on}`: the line is charged from today to `renews_on` (the plan's renewal day), exactly what `purchaseExtra`
    charges for the same pack on the same day, and the pack then renews at `list_minor` a month on that day. Server-
    computed on every read; a client-sent `prorated` is discarded. **`notice`** is a keyed refusal the basket must show
    on the line: an add-on no longer sold, or a domain line whose `period_years` is under the registry's minimum term.
    The latter is `refusal.domains.termBelowMinimum` with that minimum and its price, the same sentence checkout refuses
    with. The server never changes the term itself.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cart_line_metadata = cls()

        cart_line_metadata.additional_properties = d
        return cart_line_metadata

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
