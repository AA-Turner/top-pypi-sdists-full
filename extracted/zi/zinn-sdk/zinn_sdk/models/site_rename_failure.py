from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_rename_failure_reason import SiteRenameFailureReason
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.rename_dns_record import RenameDnsRecord


T = TypeVar("T", bound="SiteRenameFailure")


@_attrs_define
class SiteRenameFailure:
    """
    Attributes:
        domain (None | str): The domain the failed change was moving to, or null when unknown.
        reason (SiteRenameFailureReason):
        dns_record (None | RenameDnsRecord | Unset): Only for `domain_in_other_dns_account`: the record the customer
            adds at their own DNS host so the domain reaches the site; null otherwise.
    """

    domain: None | str
    reason: SiteRenameFailureReason
    dns_record: None | RenameDnsRecord | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.rename_dns_record import RenameDnsRecord  # noqa: PLC0415

        domain: None | str
        domain = self.domain

        reason = self.reason.value

        dns_record: dict[str, Any] | None | Unset
        if isinstance(self.dns_record, Unset):
            dns_record = UNSET
        elif isinstance(self.dns_record, RenameDnsRecord):
            dns_record = self.dns_record.to_dict()
        else:
            dns_record = self.dns_record

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "reason": reason,
            }
        )
        if dns_record is not UNSET:
            field_dict["dns_record"] = dns_record

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.rename_dns_record import RenameDnsRecord  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_domain(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        domain = _parse_domain(d.pop("domain"))

        reason = SiteRenameFailureReason(d.pop("reason"))

        def _parse_dns_record(data: object) -> None | RenameDnsRecord | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                dns_record_type_0 = RenameDnsRecord.from_dict(data)

                return dns_record_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RenameDnsRecord | Unset, data)

        dns_record = _parse_dns_record(d.pop("dns_record", UNSET))

        site_rename_failure = cls(
            domain=domain,
            reason=reason,
            dns_record=dns_record,
        )

        site_rename_failure.additional_properties = d
        return site_rename_failure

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
