from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="RefundTermsStatus")


@_attrs_define
class RefundTermsStatus:
    """
    Attributes:
        accepted (bool): Whether the organization agreed to the wording version in force.
        version (str): The refund-terms wording version in force.
    """

    accepted: bool
    version: str

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        version = self.version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "accepted": accepted,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accepted = d.pop("accepted")

        version = d.pop("version")

        refund_terms_status = cls(
            accepted=accepted,
            version=version,
        )

        return refund_terms_status
