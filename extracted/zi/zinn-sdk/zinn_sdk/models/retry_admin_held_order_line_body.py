from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RetryAdminHeldOrderLineBody")


@_attrs_define
class RetryAdminHeldOrderLineBody:
    """
    Attributes:
        nameservers (list[str] | Unset): Only on a held domain transfer line: the nameservers the transfer must send.
    """

    nameservers: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        nameservers: list[str] | Unset = UNSET
        if not isinstance(self.nameservers, Unset):
            nameservers = self.nameservers

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if nameservers is not UNSET:
            field_dict["nameservers"] = nameservers

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        nameservers = cast(list[str], d.pop("nameservers", UNSET))

        retry_admin_held_order_line_body = cls(
            nameservers=nameservers,
        )

        return retry_admin_held_order_line_body
