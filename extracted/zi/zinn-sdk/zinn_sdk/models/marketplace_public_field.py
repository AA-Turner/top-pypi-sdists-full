from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_field_kind import MarketplaceFieldKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePublicField")


@_attrs_define
class MarketplacePublicField:
    """
    Attributes:
        key (str):
        label (str):
        kind (MarketplaceFieldKind): What a field holds, and therefore how every surface treats it.

            ⛔ Adding a member is a spec change, not a local one: the public renderer switches over this union with
            `assertNever`, so a new kind the frontend has no control for fails the `typescript` job rather than rendering a
            blank box. That is the intended cost.
        unit (str):
        value (Any): Already masked. A `domain` arrives as `site****.com`.
        verified (bool): Whether the value carries a verification envelope, not who verified it.
        structured (bool): Whether this field may appear in JSON-LD. ⭐ Decided in the engine so the rendered array and
            the structured-data array are the same object — two filters would eventually disagree, invisibly (docs/82 §4a).
        measured_by (str | Unset): Who produced this value — `platform` for a number Zinn® measured, empty for a seller-
            declared one. Owner directive D8: a vendor can never type, edit or override a metric, so `platform` is the only
            value that carries authority.
        measured_at (str | Unset): When we last measured it, ISO-8601, or empty. ⛔ Required alongside the value rather
            than optional: a metric with no date is exactly the vendor-declared claim this mechanism replaced, and reads
            never refresh — so the age is the caller's to judge and ours to publish.
        measured_host (str | Unset): The host we actually measured, or empty. ⭐ Published so the no-up-levelling rule is
            auditable from OUTSIDE the engine: a subdomain listing showing its apex's authority is the fraud this exists to
            prevent, and naming the host lets a buyer check rather than trust.
    """

    key: str
    label: str
    kind: MarketplaceFieldKind
    unit: str
    value: Any
    verified: bool
    structured: bool
    measured_by: str | Unset = UNSET
    measured_at: str | Unset = UNSET
    measured_host: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        label = self.label

        kind = self.kind.value

        unit = self.unit

        value = self.value

        verified = self.verified

        structured = self.structured

        measured_by = self.measured_by

        measured_at = self.measured_at

        measured_host = self.measured_host

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label": label,
                "kind": kind,
                "unit": unit,
                "value": value,
                "verified": verified,
                "structured": structured,
            }
        )
        if measured_by is not UNSET:
            field_dict["measured_by"] = measured_by
        if measured_at is not UNSET:
            field_dict["measured_at"] = measured_at
        if measured_host is not UNSET:
            field_dict["measured_host"] = measured_host

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        label = d.pop("label")

        kind = MarketplaceFieldKind(d.pop("kind"))

        unit = d.pop("unit")

        value = d.pop("value")

        verified = d.pop("verified")

        structured = d.pop("structured")

        measured_by = d.pop("measured_by", UNSET)

        measured_at = d.pop("measured_at", UNSET)

        measured_host = d.pop("measured_host", UNSET)

        marketplace_public_field = cls(
            key=key,
            label=label,
            kind=kind,
            unit=unit,
            value=value,
            verified=verified,
            structured=structured,
            measured_by=measured_by,
            measured_at=measured_at,
            measured_host=measured_host,
        )

        marketplace_public_field.additional_properties = d
        return marketplace_public_field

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
