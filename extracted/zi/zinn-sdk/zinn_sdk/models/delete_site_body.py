from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.delete_site_body_reason_code import DeleteSiteBodyReasonCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="DeleteSiteBody")


@_attrs_define
class DeleteSiteBody:
    """
    Attributes:
        confirm_domain (str): The site's primary domain, as the customer typed it. Read the value to prompt for from
            `SiteDeletion.primary_domain` rather than from a `Site` object already on screen: one value on both sides is
            what stops the instruction and the check drifting apart. Example: example.com.
        reason_code (DeleteSiteBodyReasonCode | Unset): Why the site is deleted. Optional; it never changes the outcome.
        reason_note (str | Unset): The customer's own words. Optional.
    """

    confirm_domain: str
    reason_code: DeleteSiteBodyReasonCode | Unset = UNSET
    reason_note: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        confirm_domain = self.confirm_domain

        reason_code: str | Unset = UNSET
        if not isinstance(self.reason_code, Unset):
            reason_code = self.reason_code.value

        reason_note = self.reason_note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "confirm_domain": confirm_domain,
            }
        )
        if reason_code is not UNSET:
            field_dict["reason_code"] = reason_code
        if reason_note is not UNSET:
            field_dict["reason_note"] = reason_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        confirm_domain = d.pop("confirm_domain")

        _reason_code = d.pop("reason_code", UNSET)
        reason_code: DeleteSiteBodyReasonCode | Unset
        if isinstance(_reason_code, Unset):
            reason_code = UNSET
        else:
            reason_code = DeleteSiteBodyReasonCode(_reason_code)

        reason_note = d.pop("reason_note", UNSET)

        delete_site_body = cls(
            confirm_domain=confirm_domain,
            reason_code=reason_code,
            reason_note=reason_note,
        )

        return delete_site_body
