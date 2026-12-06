from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_rename_retrying_reason import SiteRenameRetryingReason

T = TypeVar("T", bound="SiteRenameRetrying")


@_attrs_define
class SiteRenameRetrying:
    """
    Attributes:
        domain (str): A fully-qualified DNS hostname, lowercase, no trailing dot. Its ending must be a real top-level
            domain (a public suffix such as com or co.uk; the reserved example, test and invalid are also accepted).
            Example: acme.example.com.
        retry_at (datetime.datetime): When the change tries again by itself (UTC).
        reason (SiteRenameRetryingReason): Why it is retrying; `our_side` is a failure on the platform's side.
    """

    domain: str
    retry_at: datetime.datetime
    reason: SiteRenameRetryingReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        retry_at = self.retry_at.isoformat()

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "retry_at": retry_at,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        retry_at = datetime.datetime.fromisoformat(d.pop("retry_at"))

        reason = SiteRenameRetryingReason(d.pop("reason"))

        site_rename_retrying = cls(
            domain=domain,
            retry_at=retry_at,
            reason=reason,
        )

        site_rename_retrying.additional_properties = d
        return site_rename_retrying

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
