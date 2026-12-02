from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.held_invoice_preview import HeldInvoicePreview
    from ..models.held_invoice_resolution import HeldInvoiceResolution


T = TypeVar("T", bound="HeldInvoiceResolveResult")


@_attrs_define
class HeldInvoiceResolveResult:
    """
    Attributes:
        resolution (HeldInvoiceResolution):
        preview (HeldInvoicePreview | None):
    """

    resolution: HeldInvoiceResolution
    preview: HeldInvoicePreview | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.held_invoice_preview import HeldInvoicePreview  # noqa: PLC0415

        resolution = self.resolution.to_dict()

        preview: dict[str, Any] | None
        if isinstance(self.preview, HeldInvoicePreview):
            preview = self.preview.to_dict()
        else:
            preview = self.preview

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resolution": resolution,
                "preview": preview,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.held_invoice_preview import HeldInvoicePreview  # noqa: PLC0415
        from ..models.held_invoice_resolution import HeldInvoiceResolution  # noqa: PLC0415

        d = dict(src_dict)
        resolution = HeldInvoiceResolution.from_dict(d.pop("resolution"))

        def _parse_preview(data: object) -> HeldInvoicePreview | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                preview_type_1 = HeldInvoicePreview.from_dict(data)

                return preview_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(HeldInvoicePreview | None, data)

        preview = _parse_preview(d.pop("preview"))

        held_invoice_resolve_result = cls(
            resolution=resolution,
            preview=preview,
        )

        held_invoice_resolve_result.additional_properties = d
        return held_invoice_resolve_result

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
