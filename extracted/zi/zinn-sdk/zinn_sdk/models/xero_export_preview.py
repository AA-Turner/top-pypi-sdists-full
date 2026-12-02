from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.xero_export_preview_kinds import XeroExportPreviewKinds


T = TypeVar("T", bound="XeroExportPreview")


@_attrs_define
class XeroExportPreview:
    """docs/76 §3.4 — what each Xero file would contain over a period, so the operator sees the row counts and the ceiling
    **before** downloading.

        Attributes:
            from_ (datetime.date): First day of the period, inclusive.
            to (datetime.date): Last day of the period, inclusive.
            max_rows (int): The per-file row ceiling `exportXero` refuses above. Reported rather than hardcoded in the
                client so a change to it cannot leave the screen quoting the old number.
            kinds (XeroExportPreviewKinds): Keyed by export kind — `invoices`, `credit_notes`, `fees`, `crypto_settlements`.
    """

    from_: datetime.date
    to: datetime.date
    max_rows: int
    kinds: XeroExportPreviewKinds
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from_ = self.from_.isoformat()

        to = self.to.isoformat()

        max_rows = self.max_rows

        kinds = self.kinds.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "from": from_,
                "to": to,
                "max_rows": max_rows,
                "kinds": kinds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.xero_export_preview_kinds import XeroExportPreviewKinds  # noqa: PLC0415

        d = dict(src_dict)
        from_ = datetime.date.fromisoformat(d.pop("from"))

        to = datetime.date.fromisoformat(d.pop("to"))

        max_rows = d.pop("max_rows")

        kinds = XeroExportPreviewKinds.from_dict(d.pop("kinds"))

        xero_export_preview = cls(
            from_=from_,
            to=to,
            max_rows=max_rows,
            kinds=kinds,
        )

        xero_export_preview.additional_properties = d
        return xero_export_preview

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
