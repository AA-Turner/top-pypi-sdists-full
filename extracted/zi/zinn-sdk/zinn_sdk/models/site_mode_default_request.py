from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteModeDefaultRequest")


@_attrs_define
class SiteModeDefaultRequest:
    """
    Attributes:
        template_key (str): A design key from the template catalogue; empty clears the default.
    """

    template_key: str

    def to_dict(self) -> dict[str, Any]:
        template_key = self.template_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "template_key": template_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        template_key = d.pop("template_key")

        site_mode_default_request = cls(
            template_key=template_key,
        )

        return site_mode_default_request
