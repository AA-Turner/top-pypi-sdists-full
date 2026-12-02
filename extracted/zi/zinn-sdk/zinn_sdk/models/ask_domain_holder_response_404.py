from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AskDomainHolderResponse404")


@_attrs_define
class AskDomainHolderResponse404:
    """
    Attributes:
        allowed (bool):
    """

    allowed: bool

    def to_dict(self) -> dict[str, Any]:
        allowed = self.allowed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "allowed": allowed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allowed = d.pop("allowed")

        ask_domain_holder_response_404 = cls(
            allowed=allowed,
        )

        return ask_domain_holder_response_404
