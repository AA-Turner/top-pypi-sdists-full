from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.bulk_site_import_defaults import BulkSiteImportDefaults


T = TypeVar("T", bound="BulkSiteImportRequest")


@_attrs_define
class BulkSiteImportRequest:
    """
    Attributes:
        csv (str): The rows' text. Comma, semicolon or tab separated; the first line is the header when it names a
            `domain` column, otherwise every line is a row in the template's order.
        defaults (BulkSiteImportDefaults | Unset): "Settings for all sites": any of these `SiteCreate` fields, applied
            to every row that leaves the matching column blank. A row naming its own `site_type` drops the batch's stack-
            specific choices (blueprint, application, PHP, theme, plugins). `footprint_acknowledged` is the shared-footprint
            warning accepted for own-CDN rows on a platform-managed line. Any other key is ignored.
        org_id (None | Unset | UUID): The account the sites belong to. Optional when you reach exactly one.
        product_line (str | Unset): The product line every row is created on (the deploy form's line).
        note (str | Unset):
    """

    csv: str
    defaults: BulkSiteImportDefaults | Unset = UNSET
    org_id: None | Unset | UUID = UNSET
    product_line: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        csv = self.csv

        defaults: dict[str, Any] | Unset = UNSET
        if not isinstance(self.defaults, Unset):
            defaults = self.defaults.to_dict()

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        product_line = self.product_line

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "csv": csv,
            }
        )
        if defaults is not UNSET:
            field_dict["defaults"] = defaults
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_site_import_defaults import BulkSiteImportDefaults  # noqa: PLC0415

        d = dict(src_dict)
        csv = d.pop("csv")

        _defaults = d.pop("defaults", UNSET)
        defaults: BulkSiteImportDefaults | Unset
        if isinstance(_defaults, Unset):
            defaults = UNSET
        else:
            defaults = BulkSiteImportDefaults.from_dict(_defaults)

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        product_line = d.pop("product_line", UNSET)

        note = d.pop("note", UNSET)

        bulk_site_import_request = cls(
            csv=csv,
            defaults=defaults,
            org_id=org_id,
            product_line=product_line,
            note=note,
        )

        bulk_site_import_request.additional_properties = d
        return bulk_site_import_request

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
