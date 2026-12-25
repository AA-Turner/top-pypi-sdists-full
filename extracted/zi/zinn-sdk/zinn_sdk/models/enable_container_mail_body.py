from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="EnableContainerMailBody")


@_attrs_define
class EnableContainerMailBody:
    """
    Attributes:
        domain (str | Unset):
    """

    domain: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if domain is not UNSET:
            field_dict["domain"] = domain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain", UNSET)

        enable_container_mail_body = cls(
            domain=domain,
        )

        return enable_container_mail_body
