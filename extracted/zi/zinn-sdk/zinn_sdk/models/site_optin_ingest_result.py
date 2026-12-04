from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_optin_ingest_result_reason import SiteOptinIngestResultReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteOptinIngestResult")


@_attrs_define
class SiteOptinIngestResult:
    """
    Attributes:
        accepted (bool):
        reason (SiteOptinIngestResultReason | Unset):
    """

    accepted: bool
    reason: SiteOptinIngestResultReason | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        reason: str | Unset = UNSET
        if not isinstance(self.reason, Unset):
            reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accepted": accepted,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accepted = d.pop("accepted")

        _reason = d.pop("reason", UNSET)
        reason: SiteOptinIngestResultReason | Unset
        if isinstance(_reason, Unset):
            reason = UNSET
        else:
            reason = SiteOptinIngestResultReason(_reason)

        site_optin_ingest_result = cls(
            accepted=accepted,
            reason=reason,
        )

        site_optin_ingest_result.additional_properties = d
        return site_optin_ingest_result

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
