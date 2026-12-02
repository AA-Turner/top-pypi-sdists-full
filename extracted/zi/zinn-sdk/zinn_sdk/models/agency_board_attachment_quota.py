from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AgencyBoardAttachmentQuota")


@_attrs_define
class AgencyBoardAttachmentQuota:
    """
    Attributes:
        used_bytes (int): Bytes this organisation already holds across every board it owns.
        limit_bytes (int): The organisation's ceiling.
        max_file_bytes (int): The largest single file accepted.
        max_per_card (int): How many files one card may hold.
    """

    used_bytes: int
    limit_bytes: int
    max_file_bytes: int
    max_per_card: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        used_bytes = self.used_bytes

        limit_bytes = self.limit_bytes

        max_file_bytes = self.max_file_bytes

        max_per_card = self.max_per_card

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "used_bytes": used_bytes,
                "limit_bytes": limit_bytes,
                "max_file_bytes": max_file_bytes,
                "max_per_card": max_per_card,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        used_bytes = d.pop("used_bytes")

        limit_bytes = d.pop("limit_bytes")

        max_file_bytes = d.pop("max_file_bytes")

        max_per_card = d.pop("max_per_card")

        agency_board_attachment_quota = cls(
            used_bytes=used_bytes,
            limit_bytes=limit_bytes,
            max_file_bytes=max_file_bytes,
            max_per_card=max_per_card,
        )

        agency_board_attachment_quota.additional_properties = d
        return agency_board_attachment_quota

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
