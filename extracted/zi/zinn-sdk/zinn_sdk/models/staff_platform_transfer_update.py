from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform_transfer_status import PlatformTransferStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="StaffPlatformTransferUpdate")


@_attrs_define
class StaffPlatformTransferUpdate:
    """
    Attributes:
        status (PlatformTransferStatus | Unset):
        note (str | Unset):
        assigned_to (str | Unset):
        staff_note (str | Unset):
        target_site_id (None | Unset | UUID):
        redirects_mapped (bool | Unset):
        redirect_count (int | Unset):
        canonicals_verified (bool | Unset):
        sitemap_submitted (bool | Unset):
        structured_data_preserved (bool | Unset):
        vendor_code (str | Unset):
        vendor_cost_amount_minor (int | Unset):
        vendor_cost_currency (str | Unset):
        preview_url (str | Unset):
    """

    status: PlatformTransferStatus | Unset = UNSET
    note: str | Unset = UNSET
    assigned_to: str | Unset = UNSET
    staff_note: str | Unset = UNSET
    target_site_id: None | Unset | UUID = UNSET
    redirects_mapped: bool | Unset = UNSET
    redirect_count: int | Unset = UNSET
    canonicals_verified: bool | Unset = UNSET
    sitemap_submitted: bool | Unset = UNSET
    structured_data_preserved: bool | Unset = UNSET
    vendor_code: str | Unset = UNSET
    vendor_cost_amount_minor: int | Unset = UNSET
    vendor_cost_currency: str | Unset = UNSET
    preview_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        note = self.note

        assigned_to = self.assigned_to

        staff_note = self.staff_note

        target_site_id: None | str | Unset
        if isinstance(self.target_site_id, Unset):
            target_site_id = UNSET
        elif isinstance(self.target_site_id, UUID):
            target_site_id = str(self.target_site_id)
        else:
            target_site_id = self.target_site_id

        redirects_mapped = self.redirects_mapped

        redirect_count = self.redirect_count

        canonicals_verified = self.canonicals_verified

        sitemap_submitted = self.sitemap_submitted

        structured_data_preserved = self.structured_data_preserved

        vendor_code = self.vendor_code

        vendor_cost_amount_minor = self.vendor_cost_amount_minor

        vendor_cost_currency = self.vendor_cost_currency

        preview_url = self.preview_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if status is not UNSET:
            field_dict["status"] = status
        if note is not UNSET:
            field_dict["note"] = note
        if assigned_to is not UNSET:
            field_dict["assigned_to"] = assigned_to
        if staff_note is not UNSET:
            field_dict["staff_note"] = staff_note
        if target_site_id is not UNSET:
            field_dict["target_site_id"] = target_site_id
        if redirects_mapped is not UNSET:
            field_dict["redirects_mapped"] = redirects_mapped
        if redirect_count is not UNSET:
            field_dict["redirect_count"] = redirect_count
        if canonicals_verified is not UNSET:
            field_dict["canonicals_verified"] = canonicals_verified
        if sitemap_submitted is not UNSET:
            field_dict["sitemap_submitted"] = sitemap_submitted
        if structured_data_preserved is not UNSET:
            field_dict["structured_data_preserved"] = structured_data_preserved
        if vendor_code is not UNSET:
            field_dict["vendor_code"] = vendor_code
        if vendor_cost_amount_minor is not UNSET:
            field_dict["vendor_cost_amount_minor"] = vendor_cost_amount_minor
        if vendor_cost_currency is not UNSET:
            field_dict["vendor_cost_currency"] = vendor_cost_currency
        if preview_url is not UNSET:
            field_dict["preview_url"] = preview_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _status = d.pop("status", UNSET)
        status: PlatformTransferStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = PlatformTransferStatus(_status)

        note = d.pop("note", UNSET)

        assigned_to = d.pop("assigned_to", UNSET)

        staff_note = d.pop("staff_note", UNSET)

        def _parse_target_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                target_site_id_type_0 = UUID(data)

                return target_site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        target_site_id = _parse_target_site_id(d.pop("target_site_id", UNSET))

        redirects_mapped = d.pop("redirects_mapped", UNSET)

        redirect_count = d.pop("redirect_count", UNSET)

        canonicals_verified = d.pop("canonicals_verified", UNSET)

        sitemap_submitted = d.pop("sitemap_submitted", UNSET)

        structured_data_preserved = d.pop("structured_data_preserved", UNSET)

        vendor_code = d.pop("vendor_code", UNSET)

        vendor_cost_amount_minor = d.pop("vendor_cost_amount_minor", UNSET)

        vendor_cost_currency = d.pop("vendor_cost_currency", UNSET)

        preview_url = d.pop("preview_url", UNSET)

        staff_platform_transfer_update = cls(
            status=status,
            note=note,
            assigned_to=assigned_to,
            staff_note=staff_note,
            target_site_id=target_site_id,
            redirects_mapped=redirects_mapped,
            redirect_count=redirect_count,
            canonicals_verified=canonicals_verified,
            sitemap_submitted=sitemap_submitted,
            structured_data_preserved=structured_data_preserved,
            vendor_code=vendor_code,
            vendor_cost_amount_minor=vendor_cost_amount_minor,
            vendor_cost_currency=vendor_cost_currency,
            preview_url=preview_url,
        )

        staff_platform_transfer_update.additional_properties = d
        return staff_platform_transfer_update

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
