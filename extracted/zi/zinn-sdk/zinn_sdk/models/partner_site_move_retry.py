from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerSiteMoveRetry")


@_attrs_define
class PartnerSiteMoveRetry:
    """
    Attributes:
        archive_url (str | Unset):
        archive_sha256 (str | Unset):
    """

    archive_url: str | Unset = UNSET
    archive_sha256: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        archive_url = self.archive_url

        archive_sha256 = self.archive_sha256

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if archive_url is not UNSET:
            field_dict["archive_url"] = archive_url
        if archive_sha256 is not UNSET:
            field_dict["archive_sha256"] = archive_sha256

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        archive_url = d.pop("archive_url", UNSET)

        archive_sha256 = d.pop("archive_sha256", UNSET)

        partner_site_move_retry = cls(
            archive_url=archive_url,
            archive_sha256=archive_sha256,
        )

        partner_site_move_retry.additional_properties = d
        return partner_site_move_retry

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
