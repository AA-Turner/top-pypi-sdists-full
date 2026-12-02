from __future__ import annotations

from collections.abc import Mapping
from io import BytesIO
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .. import types
from ..models.upload_brand_logo_body_purpose import UploadBrandLogoBodyPurpose
from ..types import UNSET, File, Unset

T = TypeVar("T", bound="UploadBrandLogoBody")


@_attrs_define
class UploadBrandLogoBody:
    """
    Attributes:
        logo (File):
        purpose (UploadBrandLogoBodyPurpose | Unset): Which mark this is. ⚖️ The owner named "logo" and "icon"
            separately on 2026-09-03, and mail needs a third: a panel wordmark is unreadable at 32px in a browser tab, and a
            light-on-dark panel mark disappears against a mail client's white background, which no reader can change.

            ⭐ One upload door with three destinations rather than three endpoints, so the vetting rules and the byte store
            cannot diverge between them. Default: UploadBrandLogoBodyPurpose.PANEL.
    """

    logo: File
    purpose: UploadBrandLogoBodyPurpose | Unset = UploadBrandLogoBodyPurpose.PANEL
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        logo = self.logo.to_tuple()

        purpose: str | Unset = UNSET
        if not isinstance(self.purpose, Unset):
            purpose = self.purpose.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "logo": logo,
            }
        )
        if purpose is not UNSET:
            field_dict["purpose"] = purpose

        return field_dict

    def to_multipart(self) -> types.RequestFiles:
        files: types.RequestFiles = []

        files.append(("logo", self.logo.to_tuple()))

        if not isinstance(self.purpose, Unset):
            files.append(("purpose", (None, str(self.purpose.value).encode(), "text/plain")))

        for prop_name, prop in self.additional_properties.items():
            files.append((prop_name, (None, str(prop).encode(), "text/plain")))

        return files

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        logo = File(payload=BytesIO(d.pop("logo")))

        _purpose = d.pop("purpose", UNSET)
        purpose: UploadBrandLogoBodyPurpose | Unset
        if isinstance(_purpose, Unset):
            purpose = UNSET
        else:
            purpose = UploadBrandLogoBodyPurpose(_purpose)

        upload_brand_logo_body = cls(
            logo=logo,
            purpose=purpose,
        )

        upload_brand_logo_body.additional_properties = d
        return upload_brand_logo_body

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
