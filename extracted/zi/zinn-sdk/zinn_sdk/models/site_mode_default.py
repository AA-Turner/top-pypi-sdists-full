from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteModeDefault")


@_attrs_define
class SiteModeDefault:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        template_key (str):
    """

    org_id: UUID
    template_key: str

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        template_key = self.template_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "template_key": template_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        template_key = d.pop("template_key")

        site_mode_default = cls(
            org_id=org_id,
            template_key=template_key,
        )

        return site_mode_default
